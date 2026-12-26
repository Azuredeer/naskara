"""Kompilasi LaTeX -> PDF dengan pembatasan keamanan.

Kontrol di level PoC (lokal):
- `-no-shell-escape` + `shell_escape=f` (kpathsea env)
- `openin_any=r`: tidak boleh membaca file tersembunyi; `openout_any=p`: tidak boleh menulis di luar
  direktori kerja maupun file tersembunyi
- `-halt-on-error`, `-interaction=nonstopmode`
- batas waktu per langkah dan total
- batas jumlah halaman output

Per proses (M9): lingkungan bersih (hanya variabel yang dibutuhkan TeX; rahasia worker tidak diteruskan), rlimit
memori/CPU/ukuran berkas/core dump (Linux), grup proses sendiri yang dimatikan seluruhnya saat waktu habis.

Isolasi tambahan diterapkan di container worker (docker-compose): user non-root, root FS read-only,
direktori kerja di tmpfs, jaringan internal tanpa akses internet, batas CPU/memori/PID.
"""

import hashlib
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

from .generator import GeneratedSource

ALLOWED_ENGINES = ("lualatex", "xelatex")
SOURCE_DATE_EPOCH = "1767225600"  # tetap -> metadata PDF deterministik


class RenderError(RuntimeError):
    """Error yang aman ditampilkan ke pengguna (tanpa path/log internal)."""

    def __init__(self, code: str, message: str, node_id: str | None = None, internal_log: str = ""):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.user_message = message
        self.node_id = node_id
        self.internal_log = internal_log


@dataclass
class RenderResult:
    pdf_path: Path
    page_count: int
    engine: str
    seconds: float
    steps: list[tuple[str, float]] = field(default_factory=list)
    aux_files: dict[str, bytes] = field(default_factory=dict)
    # Baris sumber LaTeX yang teksnya melewati margin: (lebar berlebih dalam pt, nomor baris main.tex)
    overflows: list[tuple[float, int]] = field(default_factory=list)
    # Nomor bagian (GeneratedSource.parts) tiap halaman PDF, urut halaman; "-" = sebelum bagian pertama
    page_parts: list[str] = field(default_factory=list)


# Variabel lingkungan yang diteruskan ke LaTeX/biber. SELAIN INI TIDAK DITERUSKAN: rahasia worker (DATABASE_URL,
# kunci S3, password SMTP, ...) tidak boleh terbaca oleh proses yang memproses isi tulisan pengguna (mis. lewat
# os.getenv di Lua bila suatu hari escaping bocor).
_ENV_ALLOW = {
    "PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "TMPDIR", "TEMP", "TMP", "USER", "LOGNAME",
    "TEXMFVAR", "TEXMFCACHE", "TEXMFCONFIG", "TEXMFHOME", "TEXMFLOCAL", "TEXMFSYSVAR", "TEXMFSYSCONFIG",
    "OSFONTDIR", "FONTCONFIG_FILE", "FONTCONFIG_PATH", "PERL5LIB",
    # Windows (development lokal): proses tidak dapat berjalan tanpa variabel sistem ini.
    "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA",
    "SYSTEMDRIVE", "HOMEDRIVE", "HOMEPATH", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
}

# Batas sumber daya per proses (Linux). Container juga dibatasi, tetapi batas per proses mencegah satu dokumen
# menghabiskan seluruh jatah worker yang dipakai bersama job lain.
MEMORY_LIMIT_MB = 1024   # worker: 2 job paralel × 1 GB = batas memori container (2 GB)
MAX_OUTPUT_FILE_MB = 256


def _env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k.upper() in _ENV_ALLOW}
    env.update({
        "shell_escape": "f",
        # Baca: "r" (tolak file tersembunyi). "p" juga menolak path absolut sehingga luaotfload tidak dapat
        # membaca data Unicode TeX Live di Linux. Input pengguna tetap tidak dapat memanggil \input (escape_tex +
        # mathguard), jadi ini lapisan pertahanan tambahan. Opsi LuaTeX --safer juga diuji (M9) dan ditolak:
        # luaotfload tidak dapat memuat font sehingga kompilasi gagal.
        "openin_any": "r",
        "openout_any": "p",
        "SOURCE_DATE_EPOCH": SOURCE_DATE_EPOCH,
        "FORCE_SOURCE_DATE": "1",
    })
    return env


def _limits(cpu_seconds: float, memory_mb: int) -> Callable[[], None] | None:
    """preexec_fn yang memasang rlimit pada proses anak (Linux saja; di Windows tidak tersedia)."""
    if os.name != "posix":
        return None
    import resource

    def apply() -> None:
        cpu = int(cpu_seconds) + 5
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 5))
        mem = memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem, mem))
        size = MAX_OUTPUT_FILE_MB * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_FSIZE, (size, size))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    return apply


# Berkas bantu yang dibawa ke render berikutnya (warm start) dan yang menentukan perlu-tidaknya putaran ulang.
# Berkas bantu = semua main.* hasil LaTeX selain berikut (termasuk daftar khusus, mis. main.loa untuk lampiran).
NOT_STATE = {".tex", ".log", ".pdf", ".blg", ".bbl", ".bcf", ".xml", ".out", ".synctex", ".fls", ".fdb_latexmk", ".parts"}
MAX_TEX_RUNS = 4
MAX_WARM_BYTES = 5 * 1024 * 1024


def _sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def _state_files(workdir: Path) -> list[Path]:
    return sorted(p for p in workdir.glob("main.*") if p.is_file() and p.suffix not in NOT_STATE)


def _digest(workdir: Path) -> dict[str, str | None]:
    return {p.name: _sha(p) for p in _state_files(workdir)}


def _warm_names(workdir: Path) -> list[str]:
    return [p.name for p in _state_files(workdir)] + [n for n in ("main.bbl", "main.bcf") if (workdir / n).exists()]


def _load_warm(workdir: Path, warm: dict[str, bytes] | None) -> bool:
    if not warm or sum(len(v) for v in warm.values()) > MAX_WARM_BYTES:
        return False
    for name, data in warm.items():
        # hanya nama berkas bantu sederhana "main.<ext>" (tanpa path) yang boleh ditulis
        if name.startswith("main.") and "/" not in name and "\\" not in name and not name.endswith(".sha")                 and Path(name).suffix not in {".tex", ".pdf", ".log"}:
            (workdir / name).write_bytes(data)
    return "main.aux" in warm


# "Overfull \hbox (12.3pt too wide) in paragraph at lines 120--125" / "... in alignment at lines 88--92"
OVERFULL = re.compile(r"Overfull \\hbox \(([\d.]+)pt too wide\) (?:in paragraph|in alignment|detected) at lines? (\d+)")
OVERFLOW_MIN_PT = 1.0   # di bawah ini tidak terlihat mata (TeX menoleransi beberapa pt)


def overflows_from_log(log: str) -> list[tuple[float, int]]:
    return [(float(w), int(line)) for w, line in OVERFULL.findall(log) if float(w) > OVERFLOW_MIN_PT]


RERUN_PATTERN = re.compile(r"Please rerun LaTeX|Rerun to get|Label\(s\) may have changed")
_ERROR_LINE = re.compile(r"^(?:\./)?([\w.-]+):(\d+): (.*)$", re.MULTILINE)


def _map_error(workdir: Path, log: str) -> RenderError:
    m = _ERROR_LINE.search(log)
    node_id = None
    detail = m.group(3) if m else ""
    if m and m.group(1) == "main.tex":
        lines = (workdir / "main.tex").read_text(encoding="utf-8").splitlines()
        for line in reversed(lines[: int(m.group(2))]):
            if line.startswith("% node:"):
                node_id = line[len("% node:"):].strip()
                break
    if "TeX capacity exceeded" in log:
        return RenderError("DOCUMENT_TOO_LARGE", "Dokumen terlalu besar atau terlalu kompleks untuk dirender.", node_id, log)
    if "not loadable: Unknown file format" in log or "Unable to load picture" in log:
        return RenderError("IMAGE_INVALID", "Salah satu gambar tidak dapat diproses.", node_id, log)
    # Detail teknis (nama file, pesan TeX) hanya untuk log internal, tidak untuk pengguna.
    return RenderError("RENDER_FAILED", "Dokumen gagal dirender. Tim teknis dapat melihat detail log.",
                       node_id, detail + "\n" + log)


def _run(cmd: list[str], workdir: Path, timeout: float, memory_mb: int = MEMORY_LIMIT_MB) -> tuple[int, str]:
    # Grup proses sendiri: saat waktu habis seluruh pohon proses (mis. biber/perl) dimatikan, tidak tersisa.
    proc = subprocess.Popen(
        cmd, cwd=workdir, env=_env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", start_new_session=os.name == "posix",
        preexec_fn=_limits(timeout, memory_mb),  # noqa: PLW1509 - worker prefork (tanpa thread) & hanya setrlimit
    )
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        _kill_tree(proc)
        raise RenderError("RENDER_TIMEOUT", "Waktu render habis. Coba sederhanakan dokumen atau hubungi admin.") from exc
    if os.name == "posix" and proc.returncode in (-signal.SIGXCPU, -signal.SIGKILL, -signal.SIGXFSZ):
        _kill_tree(proc)
        raise RenderError("RESOURCE_LIMIT", "Dokumen melebihi batas sumber daya render. Sederhanakan dokumen atau "
                                            "hubungi admin.", internal_log=out or "")
    return proc.returncode, out or ""


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (ProcessLookupError, PermissionError, OSError):
        pass
    proc.communicate()


def compile_pdf(
    source: GeneratedSource,
    out_pdf: Path,
    engine: str = "lualatex",
    step_timeout: float = 120.0,
    total_timeout: float = 300.0,
    max_pages: int = 500,
    keep_dir: Path | None = None,
    memory_mb: int = MEMORY_LIMIT_MB,
    warm: dict[str, bytes] | None = None,
) -> RenderResult:
    """`warm`: berkas bantu dari render sebelumnya dokumen yang sama (RenderResult.aux_files). Dengan itu
    daftar isi/nomor halaman/daftar pustaka sudah benar sejak putaran pertama, sehingga cukup 1–2 putaran."""
    if engine not in ALLOWED_ENGINES:
        raise ValueError(f"engine tidak diizinkan: {engine}")
    started = time.perf_counter()
    steps: list[tuple[str, float]] = []

    with tempfile.TemporaryDirectory(prefix="uskrender-") as tmp:
        workdir = Path(tmp)
        (workdir / "main.tex").write_text(source.main_tex, encoding="utf-8", newline="\n")
        (workdir / "refs.bib").write_text(source.bib, encoding="utf-8", newline="\n")
        for name, src in source.assets.items():
            dst = workdir / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

        tex_cmd = [engine, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error",
                   "-file-line-error", "main.tex"]
        has_bib = r"\addbibresource" in source.main_tex
        bib_hash = hashlib.sha256(source.bib.encode("utf-8")).hexdigest()
        warm_ok = _load_warm(workdir, warm)

        def check_time() -> float:
            remaining = total_timeout - (time.perf_counter() - started)
            if remaining <= 0:
                raise RenderError("RENDER_TIMEOUT", "Waktu render habis. Coba sederhanakan dokumen atau hubungi admin.")
            return remaining

        def tex(name: str) -> None:
            t0 = time.perf_counter()
            code, output = _run(tex_cmd, workdir, min(step_timeout, check_time()), memory_mb)
            steps.append((name, round(time.perf_counter() - t0, 2)))
            if code != 0:
                log_path = workdir / "main.log"
                raise _map_error(workdir, log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else output)

        try:
            # Putaran 1. Bila memakai berkas bantu dari render sebelumnya (warm start) lalu gagal, ulangi dari nol:
            # berkas bantu lama bisa berasal dari isi yang sangat berbeda.
            input_state = _digest(workdir)
            try:
                tex("tex-1")
            except RenderError:
                if not warm_ok:
                    raise
                for n in _warm_names(workdir):
                    (workdir / n).unlink(missing_ok=True)
                warm_ok, input_state = False, {}
                tex("tex-1-cold")

            # Biber hanya bila daftar referensi/sitasi berubah (bcf & isi .bib) atau .bbl belum ada.
            force = False
            if has_bib:
                bcf = _sha(workdir / "main.bcf")
                need_biber = (not warm_ok or not (workdir / "main.bbl").exists()
                              or (warm or {}).get("main.bcf.sha", b"").decode() != bcf
                              or (warm or {}).get("refs.sha", b"").decode() != bib_hash)
                if need_biber:
                    t0 = time.perf_counter()
                    code, output = _run(["biber", "--quiet", "main"], workdir, min(step_timeout, check_time()), memory_mb)
                    steps.append(("biber", round(time.perf_counter() - t0, 2)))
                    if code != 0:
                        blg = workdir / "main.blg"
                        log = blg.read_text(encoding="utf-8", errors="replace") if blg.exists() else output
                        raise RenderError("BIBLIOGRAPHY_FAILED", "Daftar pustaka gagal diproses.", internal_log=log)
                    force = True

            # Ulangi selama berkas bantu (aux/toc/lof/lot) masih berubah, seperti latexmk (maks. MAX_TEX_RUNS).
            runs = 1
            while runs < MAX_TEX_RUNS:
                state = _digest(workdir)
                log_text = (workdir / "main.log").read_text(encoding="utf-8", errors="replace")
                if not force and state == input_state and not RERUN_PATTERN.search(log_text):
                    break
                input_state, force = state, False
                runs += 1
                tex(f"tex-{runs}")

            aux_files = {n: (workdir / n).read_bytes() for n in _warm_names(workdir)}
            aux_files["main.bcf.sha"] = (_sha(workdir / "main.bcf") or "").encode()
            aux_files["refs.sha"] = bib_hash.encode()

            overflows = overflows_from_log((workdir / "main.log").read_text(encoding="utf-8", errors="replace"))
            pdf = workdir / "main.pdf"
            pages = len(PdfReader(str(pdf)).pages)
            parts_file = workdir / "main.parts"
            page_parts = parts_file.read_text(encoding="utf-8").split() if parts_file.exists() else []
            if len(page_parts) != pages:  # tidak cocok (mis. halaman tanpa shipout biasa): ekspor sebagian dimatikan
                page_parts = []
            if pages > max_pages:
                raise RenderError("DOCUMENT_TOO_LARGE", f"Dokumen melebihi batas {max_pages} halaman.")
            out_pdf.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pdf, out_pdf)
            # Log kompilasi disimpan internal (tidak ditampilkan ke pengguna) untuk diagnosis.
            shutil.copyfile(workdir / "main.log", out_pdf.with_suffix(".log"))
        finally:
            if keep_dir is not None:
                if keep_dir.exists():
                    shutil.rmtree(keep_dir)
                shutil.copytree(workdir, keep_dir)

    return RenderResult(out_pdf, pages, engine, round(time.perf_counter() - started, 2), steps, aux_files, overflows,
                        page_parts)
