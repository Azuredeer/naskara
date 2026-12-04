"""Kompilasi LaTeX -> PDF dengan pembatasan keamanan.

Kontrol di level PoC (lokal):
- `-no-shell-escape` + `shell_escape=f` (kpathsea env)
- `openin_any=r`: tidak boleh membaca file tersembunyi; `openout_any=p`: tidak boleh menulis di luar
  direktori kerja maupun file tersembunyi
- `-halt-on-error`, `-interaction=nonstopmode`
- batas waktu per langkah dan total
- batas jumlah halaman output

Isolasi tambahan diterapkan di container worker (docker-compose): user non-root, root FS read-only,
direktori kerja di tmpfs, jaringan internal tanpa akses internet, batas CPU/memori/PID.
"""

import os
import re
import shutil
import subprocess
import tempfile
import time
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


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env.update({
        "shell_escape": "f",
        # Baca: "r" (tolak file tersembunyi). "p" juga menolak path absolut sehingga luaotfload tidak dapat
        # membaca data Unicode TeX Live di Linux. Input pengguna tetap tidak dapat memanggil \input (escape_tex +
        # mathguard), jadi ini lapisan pertahanan tambahan.
        "openin_any": "r",
        "openout_any": "p",
        "SOURCE_DATE_EPOCH": SOURCE_DATE_EPOCH,
        "FORCE_SOURCE_DATE": "1",
    })
    env.pop("TEXINPUTS", None)
    return env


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


def _run(cmd: list[str], workdir: Path, timeout: float) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd, cwd=workdir, env=_env(), stdin=subprocess.DEVNULL,
            capture_output=True, timeout=timeout, text=True, encoding="utf-8", errors="replace",
        )
    except subprocess.TimeoutExpired as exc:
        raise RenderError("RENDER_TIMEOUT", "Waktu render habis. Coba sederhanakan dokumen atau hubungi admin.") from exc
    return proc.returncode, proc.stdout + proc.stderr


def compile_pdf(
    source: GeneratedSource,
    out_pdf: Path,
    engine: str = "lualatex",
    step_timeout: float = 120.0,
    total_timeout: float = 300.0,
    max_pages: int = 500,
    keep_dir: Path | None = None,
) -> RenderResult:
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
        plan = [("tex-1", tex_cmd)]
        if has_bib:
            plan.append(("biber", ["biber", "--quiet", "main"]))
        plan += [("tex-2", tex_cmd), ("tex-3", tex_cmd)]

        try:
            for name, cmd in plan:
                remaining = total_timeout - (time.perf_counter() - started)
                if remaining <= 0:
                    raise RenderError("RENDER_TIMEOUT", "Waktu render habis. Coba sederhanakan dokumen atau hubungi admin.")
                t0 = time.perf_counter()
                code, output = _run(cmd, workdir, min(step_timeout, remaining))
                steps.append((name, round(time.perf_counter() - t0, 2)))
                if code != 0:
                    log_path = workdir / ("main.blg" if name == "biber" else "main.log")
                    log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else output
                    if name == "biber":
                        raise RenderError("BIBLIOGRAPHY_FAILED", "Daftar pustaka gagal diproses.", internal_log=log)
                    raise _map_error(workdir, log)

            # Jalankan ulang (maks. 2x) jika LaTeX/biblatex meminta, seperti latexmk
            for extra in range(2):
                log_text = (workdir / "main.log").read_text(encoding="utf-8", errors="replace")
                if not RERUN_PATTERN.search(log_text):
                    break
                remaining = total_timeout - (time.perf_counter() - started)
                if remaining <= 0:
                    raise RenderError("RENDER_TIMEOUT", "Waktu render habis. Coba sederhanakan dokumen atau hubungi admin.")
                t0 = time.perf_counter()
                code, output = _run(tex_cmd, workdir, min(step_timeout, remaining))
                steps.append((f"tex-rerun-{extra + 1}", round(time.perf_counter() - t0, 2)))
                if code != 0:
                    raise _map_error(workdir, (workdir / "main.log").read_text(encoding="utf-8", errors="replace"))

            pdf = workdir / "main.pdf"
            pages = len(PdfReader(str(pdf)).pages)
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

    return RenderResult(out_pdf, pages, engine, round(time.perf_counter() - started, 2), steps)
