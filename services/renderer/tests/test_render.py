import json
import os
import shutil
from pathlib import Path

import pytest
from pypdf import PdfReader

from uskrender.compiler import compile_pdf
from uskrender.generator import ValidationFailed, generate

REPO = Path(__file__).resolve().parents[3]
FIX = REPO / "fixtures" / "dummy"
TPL = json.loads((REPO / "template-library/fakultas-matematika-dan-ilmu-pengetahuan-alam/laporan-ta-empiris.json").read_text(encoding="utf-8"))
DOC = json.loads((FIX / "document-fmipa.json").read_text(encoding="utf-8"))
REFS = json.loads((FIX / "references-fmipa.json").read_text(encoding="utf-8"))


def test_generate_fmipa_deterministic():
    a = generate(DOC, TPL, REFS, FIX / "assets")
    b = generate(DOC, TPL, REFS, FIX / "assets")
    assert a.main_tex == b.main_tex and r"\uskChapter{PENDAHULUAN}" in a.main_tex
    assert "assets/ASSET-001.png" in a.assets


def test_incomplete_document_rejected():
    doc = json.loads(json.dumps(DOC))
    doc["metadata"]["dean"] = None
    with pytest.raises(ValidationFailed) as e:
        generate(doc, TPL, REFS, FIX / "assets")
    assert any("dean.name" in x for x in e.value.errors)


def test_logo_used_when_present(tmp_path):
    for f in (FIX / "assets").iterdir():
        shutil.copy(f, tmp_path / f.name)
    shutil.copy(FIX / "assets" / "ASSET-001.png", tmp_path / "usk-logo.png")
    tex = generate(DOC, TPL, REFS, tmp_path).main_tex
    assert r"\includegraphics[width=3.5cm]{assets/usk-logo.png}" in tex and r"\uskLogoPlaceholder" not in tex.split(r"\begin{document}")[1]


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
def test_compile_fmipa(tmp_path):
    src = generate(DOC, TPL, REFS, FIX / "assets")
    result = compile_pdf(src, tmp_path / "out.pdf")
    assert result.page_count == len(PdfReader(str(result.pdf_path)).pages) >= 20


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
def test_numbering_matches_pdf_and_unnumbered_table(tmp_path):
    import copy

    import pdfplumber
    from uskcore.numbering import numbering

    doc = copy.deepcopy(DOC)
    ch3 = next(s for s in doc["sections"] if s["section_key"] == "chapter_3")
    ch3["content"]["content"].insert(0, {"type": "table", "attrs": {"id": "t-bio", "caption": "", "numbered": False},
                                         "content": [{"type": "table_row", "content": [{"type": "table_cell", "content": [
                                             {"type": "paragraph", "attrs": {"id": "pbio"}, "content": [{"type": "text", "text": "TabelTanpaNomor"}]}]}]}]})
    nums = numbering(doc, TPL)
    result = compile_pdf(generate(doc, TPL, REFS, FIX / "assets"), tmp_path / "out.pdf")
    with pdfplumber.open(result.pdf_path) as pdf:
        pages = ["".join((p.extract_text() or "").split()) for p in pdf.pages]
    text = "".join(pages)
    assert "TabelTanpaNomor" in text
    for v in nums.values():
        if v["kind"] in ("table", "figure"):
            assert v["label"].replace(" ", "") + "." in text, v["label"]   # "Tabel2.1." di caption
        elif v["kind"] == "equation":
            assert v["label"] in text, v["label"]
    # Halaman judul: baris tujuan dipusatkan (tidak tergeser indentasi paragraf pertama)
    with pdfplumber.open(result.pdf_path) as pdf:
        page = pdf.pages[0]
        lines = {}
        for w in page.extract_words():
            lines.setdefault(round(w["top"]), []).append(w)
        centers = [(min(w["x0"] for w in ws) + max(w["x1"] for w in ws)) / 2 for top, ws in lines.items()
                   if any(w["text"].startswith(("Diajukan", "memenuhi")) for w in ws)]
        assert len(centers) == 2 and abs(centers[0] - centers[1]) < 2


def _line_gaps(pdf_path: Path, page_index: int, size: float = 12.0) -> list[float]:
    """Jarak antarbaseline (pt) untuk teks berukuran `size` pada satu halaman."""
    ys: set[float] = set()

    def visit(text, cm, tm, _fd, fs):  # type: ignore[no-untyped-def]
        m = cm or [1, 0, 0, 1, 0, 0]
        if text.strip() and abs(fs * tm[3] * m[3] - size) < 0.3:
            ys.add(round(m[5] + tm[5] * m[3], 1))

    PdfReader(str(pdf_path)).pages[page_index].extract_text(visitor_text=visit)
    s = sorted(ys, reverse=True)
    return [round(a - b, 2) for a, b in zip(s, s[1:], strict=False)]


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
def test_line_spacing_calibrated_to_official_template(tmp_path):
    """K11: '1,5 spasi' Word untuk Times New Roman 12 pt = 20,7 pt antarbaseline; spasi tunggal = 13,8 pt.

    Nilai acuan diukur dari `template/template TA 2024.pdf` (resmi): Kata Pengantar (hlm. 7) 20,7 pt;
    Abstrak (hlm. 5) 13,8 pt. Lihat docs/16-m7a-pilot-backend.md.
    """
    result = compile_pdf(generate(DOC, TPL, REFS, FIX / "assets"), tmp_path / "out.pdf")
    reader = PdfReader(str(result.pdf_path))
    titles = [(p.extract_text() or "").strip().split("\n")[0] for p in reader.pages]
    body = titles.index(next(t for t in titles if t.startswith("BAB I")))
    abstract = titles.index("ABSTRAK")
    gaps = _line_gaps(result.pdf_path, body)
    # jarak antarbaseline = 13,8 pt x nilai spasi template (1,5 -> 20,7 pt; 1,3 -> 17,9 pt seperti contoh TA)
    expected = round(13.8 * TPL["rules"]["typography.line_spacing"]["value"], 1)
    assert sum(1 for g in gaps if abs(g - expected) <= 0.2) >= 0.7 * len(gaps), (expected, gaps)
    single = _line_gaps(result.pdf_path, abstract)
    assert sum(1 for g in single if abs(g - 13.8) <= 0.15) >= 3, single


# --- isolasi proses (M9) ----------------------------------------------------------------------

def test_latex_env_excludes_worker_secrets(monkeypatch):
    from uskrender.compiler import _env

    for k, v in {"DATABASE_URL": "postgresql://u:rahasia@db/x", "S3_SECRET_KEY": "s3", "SMTP_PASSWORD": "smtp",
                 "REDIS_URL": "redis://r", "TEXINPUTS": "/etc//", "AWS_SECRET_ACCESS_KEY": "aws"}.items():
        monkeypatch.setenv(k, v)
    env = _env()
    assert not {"DATABASE_URL", "S3_SECRET_KEY", "SMTP_PASSWORD", "REDIS_URL", "TEXINPUTS",
                "AWS_SECRET_ACCESS_KEY"} & set(env)
    assert "PATH" in env and env["openin_any"] == "r" and env["openout_any"] == "p" and env["shell_escape"] == "f"


@pytest.mark.skipif(os.name != "posix", reason="rlimit hanya di Linux (worker)")
def test_child_process_gets_resource_limits():
    import resource
    import subprocess
    import sys

    from uskrender.compiler import _limits

    code = ("import resource as r; print(r.getrlimit(r.RLIMIT_AS)[0], r.getrlimit(r.RLIMIT_CPU)[0], "
            "r.getrlimit(r.RLIMIT_FSIZE)[0], r.getrlimit(r.RLIMIT_CORE)[0])")
    out = subprocess.run([sys.executable, "-c", code], preexec_fn=_limits(10, 512), capture_output=True, text=True,
                         check=True).stdout.split()
    assert [int(x) for x in out] == [512 * 1024 * 1024, 15, 256 * 1024 * 1024, 0]
    assert resource.getrlimit(resource.RLIMIT_AS)[0] != 512 * 1024 * 1024    # proses induk tidak ikut dibatasi


@pytest.mark.skipif(os.name != "posix", reason="grup proses hanya di Linux (worker)")
def test_timeout_kills_whole_process_group(tmp_path):
    import time

    from uskrender.compiler import RenderError, _run

    marker = tmp_path / "masih-hidup"
    t0 = time.monotonic()
    with pytest.raises(RenderError) as e:
        _run(["sh", "-c", f"(sleep 3; touch {marker}) & sleep 30"], tmp_path, timeout=1)
    assert e.value.code == "RENDER_TIMEOUT" and time.monotonic() - t0 < 5
    time.sleep(3.5)
    assert not marker.exists()                                               # anak di latar juga dimatikan


@pytest.mark.skipif(os.name != "posix", reason="rlimit hanya di Linux (worker)")
def test_memory_hog_is_stopped(tmp_path):
    import sys

    from uskrender.compiler import _run

    code, out = _run([sys.executable, "-c", "x = bytearray(600 * 1024 * 1024)"], tmp_path, timeout=10, memory_mb=256)
    assert code != 0 and "MemoryError" in out


def test_draft_renders_incomplete_document_with_markers_and_watermark():
    doc = json.loads(json.dumps(DOC))
    doc["metadata"]["dean"] = None
    doc["metadata"]["supervisors"] = []
    src = generate(doc, TPL, REFS, FIX / "assets", draft=True)
    body = src.main_tex.split(r"\begin{document}")[1]
    assert "Nama dekan belum diisi" in body and "Pembimbing 1 belum diisi" in body
    assert "draftwatermark" in src.main_tex
    # dokumen final tetap ditolak; dokumen lengkap tanpa draf tidak diberi watermark
    with pytest.raises(ValidationFailed):
        generate(doc, TPL, REFS, FIX / "assets")
    assert "draftwatermark" not in generate(DOC, TPL, REFS, FIX / "assets").main_tex


@pytest.mark.skipif(shutil.which("lualatex") is None, reason="butuh TeX Live")
def test_compile_draft(tmp_path):
    doc = json.loads(json.dumps(DOC))
    doc["metadata"]["dean"] = None
    result = compile_pdf(generate(doc, TPL, REFS, FIX / "assets", draft=True), tmp_path / "draft.pdf")
    assert result.page_count > 5


@pytest.mark.skipif(shutil.which("lualatex") is None, reason="butuh TeX Live")
def test_warm_start_single_pass_and_identical_pdf(tmp_path):
    """Berkas bantu render sebelumnya → cukup 1 putaran, PDF identik dengan render dari nol."""
    src = generate(DOC, TPL, REFS, FIX / "assets")
    cold = compile_pdf(src, tmp_path / "cold.pdf")
    warm = compile_pdf(src, tmp_path / "warm.pdf", warm=cold.aux_files)
    assert [s for s, _ in warm.steps] == ["tex-1"]
    assert (tmp_path / "cold.pdf").read_bytes() == (tmp_path / "warm.pdf").read_bytes()
    assert "main.loa" in cold.aux_files          # daftar khusus (lampiran) ikut terbawa


@pytest.mark.skipif(shutil.which("lualatex") is None, reason="butuh TeX Live")
def test_warm_start_from_unrelated_aux_falls_back_to_cold(tmp_path):
    src = generate(DOC, TPL, REFS, FIX / "assets")
    bad = {"main.aux": b"\\undefinedcommandxyz\n", "main.bcf": b"x"}
    result = compile_pdf(src, tmp_path / "out.pdf", warm=bad)
    assert result.page_count > 5


@pytest.mark.skipif(shutil.which("lualatex") is None, reason="butuh TeX Live")
def test_long_title_stays_within_margins(tmp_path):
    """Judul panjang di tabel identitas (pengesahan, pernyataan bebas plagiasi) dibungkus, tidak keluar batas."""
    doc = json.loads(json.dumps(DOC))
    doc["metadata"]["title"] = ("Analisis Pengaruh Variasi Suhu dan Kelembapan terhadap Pertumbuhan Mikroorganisme "
                                "Pengurai pada Tanah Gambut di Kawasan Pesisir Kabupaten Aceh Besar Tahun 2024")
    result = compile_pdf(generate(doc, TPL, REFS, FIX / "assets"), tmp_path / "out.pdf", keep_dir=tmp_path / "work")
    log = (tmp_path / "work" / "main.log").read_text(encoding="utf-8", errors="replace")
    import re
    overfull = [float(m) for m in re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", log)]
    assert not [x for x in overfull if x > 2], f"teks keluar batas: {overfull}"
    assert result.page_count > 5


def test_column_spec_respects_width_and_proportions():
    from uskrender.generator import column_spec
    spec = column_spec(3, 0.5, [1, 3, 1])
    assert spec.count("p{") == 3 and "*500/1000" in spec
    assert "*200/1000" in spec and "*600/1000" in spec          # proporsi 1:3:1
    assert "*1000/1000" in column_spec(2, 5)                     # dibatasi maks. penuh
    assert column_spec(2, None, [1]).count("*500/1000") == 2     # proporsi tidak cocok → rata


@pytest.mark.skipif(shutil.which("lualatex") is None, reason="butuh TeX Live")
def test_table_width_and_column_widths_compile_within_margins(tmp_path):
    import re
    doc = json.loads(json.dumps(DOC))
    tables = [n for s in doc["sections"] for n in s["content"]["content"] if n["type"] == "table"]
    tables[0]["attrs"]["width_ratio"] = 0.6
    tables[0]["attrs"]["col_widths"] = [1] + [3] * (len(tables[0]["content"][0]["content"]) - 1)
    result = compile_pdf(generate(doc, TPL, REFS, FIX / "assets"), tmp_path / "out.pdf", keep_dir=tmp_path / "work")
    log = (tmp_path / "work" / "main.log").read_text(encoding="utf-8", errors="replace")
    assert not [float(x) for x in re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", log) if float(x) > 2]
    assert result.page_count > 5


def test_statement_pages_numbered_unless_hidden():
    tex = generate(DOC, TPL, REFS, FIX / "assets").main_tex
    body = tex.split(r"\begin{document}")[1]
    # Pedoman: hanya Halaman Judul & Pengesahan yang nomornya disembunyikan; halaman pernyataan bernomor.
    plag = body.split(r"\uskStatementHead{PERNYATAAN BEBAS PLAGIASI}")[1].split(r"\clearpage")[0]
    assert r"\uskHidePageNumber" not in plag and r"\uskFrontTocEntry{Pernyataan Bebas Plagiasi}" in plag
    appr = body.split(r"\uskApprovalHead")[1].split(r"\uskFormFooter")[0]
    assert r"\uskHidePageNumber" in appr
    assert r"\uskBackTocEntry{DAFTAR KEPUSTAKAAN}" not in body and "{DAFTAR PUSTAKA}{DAFTAR PUSTAKA}" in body


def test_identity_spacing_and_bold_keywords():
    tex = generate(DOC, TPL, REFS, FIX / "assets").main_tex
    assert r"{\renewcommand{\uskIdentitySpasi}{1.3}\begin{uskIdentity}" in tex
    assert r"\uskKeywords{\textbf{Kata kunci:}}" in tex


@pytest.mark.parametrize("style,expect,absent", [
    ("three_line", [r"\uskTableRules{\toprule}{\midrule}{\bottomrule}"], []),
    ("grid", [r"\uskTableRules{\hline}{\hline}{\hline}", "{|>{"], [r"\toprule"]),
    ("header_line", [r"\uskTableRules{}{\hline}{}"], []),
    ("header_box", [r"\uskTableRules{\toprule}{\midrule}{}"], [r"\bottomrule"]),
    ("none", [r"\uskTableRules{}{}{}"], []),
])
def test_table_border_styles(style, expect, absent):
    doc = json.loads(json.dumps(DOC))
    tables = [n for s in doc["sections"] for n in s["content"]["content"] if n["type"] == "table"]
    tables[0]["attrs"]["border_style"] = style
    tex = generate(doc, TPL, REFS, FIX / "assets").main_tex
    body = tex.split(r"\begin{document}")[1]
    first = body[body.index(r"\uskTableRules"):].split(r"\uskTableEnd")[0]
    for e in expect:
        assert e in first
    for a in absent:
        assert a not in first


# --- Template FKP USK 2024 (Skripsi & Proposal) ---------------------------------------------------------------
FKP = REPO / "template-library" / "fakultas-kelautan-dan-perikanan"


def _fkp_doc(template: dict) -> dict:
    """Dokumen contoh FMIPA disesuaikan ke bagian template FKP (bagian yang tidak ada di template dibuang)."""
    import copy

    doc = copy.deepcopy(DOC)
    keys = {s["key"] for s in template["structure"]}
    doc["sections"] = [s for s in doc["sections"] if s["section_key"] in keys]
    doc["metadata"]["degree"] = "Sarjana Perikanan"
    return doc


def test_chapter_title_can_be_changed_by_student():
    """Judul bab template hanya bawaan: judul pilihan mahasiswa yang tercetak; kosong = judul template."""
    tpl = json.loads((FKP / "skripsi.json").read_text(encoding="utf-8"))
    doc = _fkp_doc(tpl)
    chapters = [s for s in doc["sections"] if s["section_key"].startswith("chapter_")]
    chapters[0]["title"] = "LATAR BELAKANG DAN TUJUAN"
    chapters[1]["title"] = None
    tex = generate(doc, tpl, REFS, FIX / "assets").main_tex
    assert r"\uskChapter{LATAR BELAKANG DAN TUJUAN}" in tex and r"\uskChapter{PENDAHULUAN}" not in tex
    assert r"\uskChapter{TINJAUAN PUSTAKA}" in tex


@pytest.mark.parametrize("name", ["skripsi.json", "proposal-skripsi.json"])
def test_generate_fkp(name, tmp_path):
    tpl = json.loads((FKP / name).read_text(encoding="utf-8"))
    for f in (FIX / "assets").iterdir():
        shutil.copy(f, tmp_path / f.name)
    shutil.copy(FIX / "assets" / "ASSET-001.png", tmp_path / "logo.png")
    tex = generate(_fkp_doc(tpl), tpl, REFS, tmp_path).main_tex
    # Logo berdiameter 5,0 cm (pedoman FKP hlm. 4 & 11), bukan bawaan 3,5 cm
    assert r"\includegraphics[width=5cm]{assets/logo.png}" in tex
    assert "Fakultas Kelautan dan Perikanan" in tex and r"\uskChapter{PENDAHULUAN}" in tex
    if name == "skripsi.json":
        assert r"\uskChapter{PENUTUP}" in tex
    else:
        assert "PROPOSAL SKRIPSI" in tex and r"\uskChapter{PENUTUP}" not in tex


def test_logo_width_param_is_bounded():
    from uskrender.generator import _logo_width

    assert _logo_width("5cm") == "5cm" and _logo_width("45mm") == "4.5cm"
    assert _logo_width(None) == "3.5cm" and _logo_width("5in") == "3.5cm" and _logo_width("99cm") == "8cm"


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
def test_compile_fkp_skripsi(tmp_path):
    tpl = json.loads((FKP / "skripsi.json").read_text(encoding="utf-8"))
    result = compile_pdf(generate(_fkp_doc(tpl), tpl, REFS, FIX / "assets"), tmp_path / "out.pdf")
    assert result.page_count >= 15
    if os.environ.get("USK_KEEP_PDF"):
        shutil.copy(result.pdf_path, os.environ["USK_KEEP_PDF"])


# --- Template FH USK 2018-2023 (Skripsi, Memorandum Hukum, Studi Kasus, Usulan Penelitian) ------------------
FH = REPO / "template-library" / "fakultas-hukum"
FH_TEMPLATES = ["skripsi-ilmu-hukum.json", "memorandum-hukum-ilmu-hukum.json", "studi-kasus-ilmu-hukum.json",
                "usulan-penelitian-skripsi-ilmu-hukum.json", "tugas-akhir.json", "proposal-tugas-akhir.json"]


def _fh_doc(template: dict) -> dict:
    doc = _fkp_doc(template)
    # Urutan bagian mengikuti template (FH: Riwayat Hidup sebelum Lampiran, FMIPA sebaliknya)
    order = {s["key"]: i for i, s in enumerate(template["structure"])}
    doc["sections"].sort(key=lambda s: order[s["section_key"]])
    doc["metadata"]["degree"] = "Sarjana Hukum"
    doc["metadata"]["study_program"] = "Ilmu Hukum"
    return doc


@pytest.mark.parametrize("name", FH_TEMPLATES)
def test_generate_fh(name):
    tpl = json.loads((FH / name).read_text(encoding="utf-8"))
    tex = generate(_fh_doc(tpl), tpl, REFS, FIX / "assets").main_tex
    preamble, body = tex.split(r"\begin{document}")
    # Pedoman FH hlm. 43-45: margin 4-4-3-3 cm, 2 spasi, alinea menjorok lima ketukan, nomor halaman kanan atas
    assert "top=4cm" in preamble and "left=4cm" in preamble and "bottom=3cm" in preamble and "right=3cm" in preamble
    assert r"\uskSetSpasi{2}" in preamble and r"\setlength{\parindent}{1.27cm}" in preamble
    assert r"\fancypagestyle{uskmain}{\uskPosTopRight}" in preamble
    # Layout pack 0.3.0: halaman bertajuk bab di tengah bawah, sub bab A./1./a., catatan kaki Turabian,
    # jarak antarsumber 2 spasi (1 spasi di dalam entri -> tambahan 1 spasi)
    assert r"\pagestyle{uskmain}\fancypagestyle{plain}{\uskPosBottomCenter}" in preamble
    assert r"\renewcommand{\thesection}{\Alph{section}}" in preamble and r"{\thesection.}{1em}" in preamble
    assert "style=verbose-trad2" in preamble and r"\footcite" in preamble
    assert r"\setlength{\bibitemsep}{1\uskSpasi}" in preamble
    assert "UNIVERSITAS SYIAH KUALA" in body and r"\uskChapter{PENDAHULUAN}" in body
    if name.startswith(("usulan-", "proposal-")):
        assert "USULAN PENELITIAN" in body and "DEWAN PENGARAH" in body and r"\uskChapter{KERANGKA PENULISAN}" in body
    else:
        assert "PERNYATAAN KEASLIAN" in body and "DEWAN PENGUJI" in body and r"\uskChapter{PENUTUP}" in body
        assert {"skripsi": "SKRIPSI", "tugas": "SKRIPSI", "memorandum": "MEMORANDUM HUKUM",
                "studi": "STUDI KASUS"}[name.split("-")[0]] in body
    # Dewan Penguji/Pengarah + Dekan/Ketua Bagian dalam satu halaman: label & tanda tangan berspasi tunggal
    page = body.split("% page:approval_page")[1].split("% page:")[0]
    assert page.index(r"\begingroup\uskSetSpasi{1}") < page.index(r"\uskCenterLabel") < page.index(r"\endgroup")


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
@pytest.mark.parametrize("name", ["skripsi-ilmu-hukum.json", "usulan-penelitian-skripsi-ilmu-hukum.json"])
def test_compile_fh(name, tmp_path):
    tpl = json.loads((FH / name).read_text(encoding="utf-8"))
    result = compile_pdf(generate(_fh_doc(tpl), tpl, REFS, FIX / "assets"), tmp_path / "out.pdf")
    assert result.page_count >= 10
    # Halaman pengesahan muat satu halaman: halaman sesudahnya diawali judul bagian berikutnya
    reader = PdfReader(str(result.pdf_path))
    texts = [p.extract_text() or "" for p in reader.pages]
    i = next(n for n, t in enumerate(texts) if "PENGESAHAN" in t)
    assert ("ABSTRAK" if name.startswith("skripsi") else "DAFTAR ISI") in texts[i + 1]
    if os.environ.get("USK_KEEP_PDF"):
        shutil.copy(result.pdf_path, Path(os.environ["USK_KEEP_PDF"]) / name.replace(".json", ".pdf"))


# --- Template Fakultas Teknik USK: satu template umum; format prodi dipilih di data dokumen --------------------------
FT = REPO / "template-library" / "fakultas-teknik"
FT_PRODI = {"teknik_industri": "Teknik Industri", "teknik_mesin": "Teknik Mesin", "d3_teknik_listrik": "Teknik Listrik"}
# (berkas template, pilihan format prodi): setiap panduan prodi lama tetap teruji lewat pilihan formatnya
FT_CASES = [("tugas-akhir.json", "umum"), ("tugas-akhir.json", "teknik_industri"), ("tugas-akhir.json", "teknik_mesin"),
            ("tugas-akhir.json", "d3_teknik_listrik"), ("proposal-tugas-akhir.json", "umum"),
            ("proposal-tugas-akhir.json", "teknik_industri"), ("proposal-tugas-akhir.json", "teknik_mesin"),
            ("tesis.json", "umum")]


def _ft_case(name: str, fmt: str) -> tuple[dict, dict]:
    from uskcore.options import apply_options

    tpl = json.loads((FT / name).read_text(encoding="utf-8"))
    pick = {"metadata": {"format_options": {"format_prodi": fmt}}}
    doc = _fh_doc(apply_options(tpl, pick))   # bagian dokumen mengikuti susunan format terpilih
    doc["metadata"]["format_options"] = {"format_prodi": fmt}
    doc["metadata"]["degree"] = {"d3_teknik_listrik": "Ahli Madya"}.get(fmt, "Magister Teknik" if name == "tesis.json"
                                                                      else "Sarjana Teknik")
    # Format umum dipakai prodi tanpa panduan sendiri, mis. Teknik Sipil
    doc["metadata"]["study_program"] = FT_PRODI.get(fmt, "Teknik Sipil")
    doc["metadata"]["month"] = "Januari"
    return tpl, doc


def test_ft_library_has_one_general_template_per_document_type():
    assert sorted(p.name for p in FT.glob("*.json")) == ["proposal-tugas-akhir.json", "tesis.json", "tugas-akhir.json"]


@pytest.mark.parametrize(("name", "fmt"), FT_CASES)
def test_generate_ft(name, fmt):
    tpl, doc = _ft_case(name, fmt)
    tex = generate(doc, tpl, REFS, FIX / "assets").main_tex
    preamble, body = tex.split(r"\begin{document}")
    # Semua format FT: A4, Times 12 pt, 1,5 spasi, margin kiri 4 cm dan kanan 3 cm
    assert r"\uskSetSpasi{1.5}" in preamble and "left=4cm" in preamble and "right=3cm" in preamble
    if fmt == "teknik_mesin":
        # Teknik Mesin: margin atas 4 cm (5 cm di halaman bab), nomor halaman isi kanan atas (bab: tengah bawah),
        # alinea 7 ketukan
        assert "top=4cm" in preamble and r"\fancypagestyle{uskmain}{\uskPosTopRight}" in preamble
        assert r"\titlespacing*{\chapter}{0pt}{1cm}" in preamble
        assert r"\fancypagestyle{plain}{\uskPosBottomCenter}" in preamble
        assert r"\setlength{\parindent}{1.78cm}" in preamble and "LEMBARAN PENGESAHAN" in body
    else:
        assert "top=3cm" in preamble and r"\fancypagestyle{uskmain}{\uskPosTopRight}" not in preamble
    if fmt == "teknik_industri":
        # Teknik Industri: subbab tingkat 2 12 pt (tingkat 1 14 pt), keterangan 10 pt, 12 pt antarsumber
        assert r"\fontsize{14pt}" in preamble and r"\titleformat{\subsection}[hang]{\normalfont\bfseries\fontsize{12pt}" in preamble
        assert r"\DeclareCaptionFont{usksize}{\fontsize{10pt}" in preamble and "usksize}" in preamble
        assert r"\setlength{\bibitemsep}{0.87\uskSpasi}" in preamble
    else:
        assert "usksize" not in preamble
    expected = {"teknik_industri": "apa", "d3_teknik_listrik": "authoryear"}.get(fmt, "ieee")
    assert f"style={expected}" in preamble
    assert "UNIVERSITAS SYIAH KUALA" in body
    if fmt == "umum":
        # Format umum: prodi dari data dokumen, bukan teks Teknik Komputer/Teknik Elektro
        assert "Teknik Sipil" in body and "Elektro" not in body
    if name == "tesis.json":
        assert "TESIS" in body and "SKRIPSI" not in body
    page = body.split("% page:approval_page")[1].split("% page:")[0]
    assert page.index(r"\begingroup\uskSetSpasi{1}") < page.index(r"\uskCenterLabel") < page.index(r"\endgroup")


def test_ft_citation_choice_overrides_prodi_format():
    tpl, doc = _ft_case("tugas-akhir.json", "teknik_mesin")
    doc["metadata"]["format_options"]["gaya_rujukan"] = "apa"
    preamble = generate(doc, tpl, REFS, FIX / "assets").main_tex.split(r"\begin{document}")[0]
    assert "style=apa" in preamble and "top=4cm" in preamble


def test_ft_section_not_used_by_chosen_format_is_skipped():
    """Bagian yang tidak dipakai format terpilih (Teknik Mesin: tanpa pernyataan keaslian) tetap tersimpan, tidak dicetak."""
    tpl, doc = _ft_case("tugas-akhir.json", "umum")
    doc["metadata"]["format_options"] = {"format_prodi": "teknik_mesin"}
    assert any(s["section_key"] == "abstract_en" for s in doc["sections"])
    tex = generate(doc, tpl, REFS, FIX / "assets", draft=True).main_tex
    assert "% section:" + next(s["id"] for s in doc["sections"] if s["section_key"] == "abstract_en") not in tex


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
@pytest.mark.parametrize(("name", "fmt"), FT_CASES)
def test_compile_ft(name, fmt, tmp_path):
    tpl, doc = _ft_case(name, fmt)
    result = compile_pdf(generate(doc, tpl, REFS, FIX / "assets"), tmp_path / "out.pdf")
    assert result.page_count >= 6
    # Halaman pengesahan muat satu halaman: NIP penanda tangan tidak terlempar ke halaman sesudahnya
    reader = PdfReader(str(result.pdf_path))
    texts = [p.extract_text() or "" for p in reader.pages]
    i = next(n for n, t in enumerate(texts) if "ENGESAHAN" in t.upper())
    assert "NIP" not in texts[i + 1]
    if os.environ.get("USK_KEEP_PDF"):
        shutil.copy(result.pdf_path, Path(os.environ["USK_KEEP_PDF"]) / f"ft-{name.replace('.json', '')}-{fmt}.pdf")


# --- Template FKG USK 2026 (Tugas Akhir & Proposal) -----------------------------------------------------------
FKG = REPO / "template-library" / "fakultas-kedokteran-gigi"


def _suffix_ids(node, suffix: str) -> None:
    if isinstance(node, dict):
        attrs = node.get("attrs")
        if isinstance(attrs, dict) and attrs.get("id"):
            attrs["id"] = f"{attrs['id']}{suffix}"
        for v in node.values():
            _suffix_ids(v, suffix)
    elif isinstance(node, list):
        for v in node:
            _suffix_ids(v, suffix)


def _fkg_doc(template: dict) -> dict:
    """Dokumen contoh FMIPA (5 bab) dilengkapi Bab 6-7 dan diurutkan mengikuti template FKG."""
    import copy

    doc = copy.deepcopy(DOC)
    keys = [s["key"] for s in template["structure"]]
    secs = list(doc["sections"])
    last = next(s for s in secs if s["section_key"] == "chapter_5")
    for n in (6, 7):
        if f"chapter_{n}" in keys:
            extra = copy.deepcopy(last)
            extra.update(id=f"sec-chapter_{n}", section_key=f"chapter_{n}", title=None)
            _suffix_ids(extra["content"], f"-{n}")
            secs.append(extra)
    secs = [s for s in secs if s["section_key"] in keys]
    secs.sort(key=lambda s: keys.index(s["section_key"]))
    doc["sections"] = secs
    doc["metadata"]["degree"] = "Sarjana Kedokteran Gigi"
    return doc


@pytest.mark.parametrize("name", ["tugas-akhir.json", "proposal-tugas-akhir.json"])
def test_generate_fkg(name, tmp_path):
    tpl = json.loads((FKG / name).read_text(encoding="utf-8"))
    tex = generate(_fkg_doc(tpl), tpl, REFS, FIX / "assets").main_tex
    assert "Fakultas Kedokteran Gigi" in tex and r"\uskChapter{PENDAHULUAN}" in tex
    # Halaman isi kanan atas, halaman pertama bab tengah bawah; bab "BAB 1" angka Arab; sitasi bernomor (Vancouver)
    assert r"\fancypagestyle{plain}{\uskPosBottomCenter}" in tex
    assert "style=numeric" in tex
    assert "HALAMAN PERSETUJUAN" in tex
    if name == "tugas-akhir.json":
        assert r"\uskChapter{KESIMPULAN DAN SARAN}" in tex and "HALAMAN PENGESAHAN" in tex
        assert "HALAMAN PERNYATAAN ORISINALITAS" in tex
    else:
        assert "PROPOSAL PENELITIAN" in tex and r"\uskChapter{PEMBAHASAN}" not in tex


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
@pytest.mark.parametrize("name", ["tugas-akhir.json", "proposal-tugas-akhir.json"])
def test_compile_fkg(name, tmp_path):
    tpl = json.loads((FKG / name).read_text(encoding="utf-8"))
    src = generate(_fkg_doc(tpl), tpl, REFS, FIX / "assets")
    result = compile_pdf(src, tmp_path / "out.pdf")
    assert result.page_count >= 10
    # Peta halaman → bagian untuk ekspor sebagian: satu entri per halaman, halaman 1 = sampul, urut tidak mundur
    assert len(result.page_parts) == result.page_count and result.page_parts[0] == "0"
    marks = [int(x) for x in result.page_parts]
    assert marks == sorted(marks) and max(marks) == len(src.parts) - 1
    if os.environ.get("USK_KEEP_PDF"):
        shutil.copy(result.pdf_path, Path(os.environ["USK_KEEP_PDF"]) / f"fkg-{name.replace('.json', '')}.pdf")


def test_generate_lists_parts_in_print_order():
    """Ekspor sebagian: setiap bagian diberi penanda \\uskPart{n} sesuai urutan cetak."""
    tpl = json.loads((FKG / "tugas-akhir.json").read_text(encoding="utf-8"))
    src = generate(_fkg_doc(tpl), tpl, REFS, FIX / "assets")
    labels = [p["label"] for p in src.parts]
    assert labels[0] == "Halaman sampul" and "Bab 1: PENDAHULUAN" in labels and "DAFTAR PUSTAKA" in labels
    assert labels.index("Bab 1: PENDAHULUAN") < labels.index("Bab 7: KESIMPULAN DAN SARAN") < labels.index("DAFTAR PUSTAKA")
    assert all(f"\\uskPart{{{i}}}" in src.main_tex for i in range(len(src.parts)))
    assert len({p["id"] for p in src.parts}) == len(src.parts)


# --- Template Fakultas Pertanian USK 2021 (Diploma/Sarjana & Magister) -------------------------------------------
FP = REPO / "template-library" / "fakultas-pertanian"
FP_CASES = [("tugas-akhir.json", {}), ("tugas-akhir.json", {"jenjang": "diploma", "bidang_penelitian": "non_eksakta"}),
            ("tesis.json", {})]


def _fp_case(name: str, options: dict) -> tuple[dict, dict]:
    from uskcore.options import apply_options

    tpl = json.loads((FP / name).read_text(encoding="utf-8"))
    doc = _fh_doc(apply_options(tpl, {"metadata": {"format_options": options}}))
    doc["metadata"].update(format_options=options, study_program="Agroteknologi", birth_place_date="Banda Aceh, 1 Januari 2000",
                           title_en="Example title",
                           degree={"diploma": "Ahli Madya"}.get(options.get("jenjang", ""),
                                                               "Magister Pertanian" if name == "tesis.json" else "Sarjana Pertanian"))
    return tpl, doc


@pytest.mark.parametrize(("name", "options"), FP_CASES)
def test_generate_fp(name, options):
    tpl, doc = _fp_case(name, options)
    tex = generate(doc, tpl, REFS, FIX / "assets").main_tex
    preamble, body = tex.split(r"\begin{document}")
    assert "top=3cm" in preamble and "bottom=2.5cm" in preamble and "left=3cm" in preamble and "right=2.5cm" in preamble
    assert r"\fancypagestyle{uskmain}{\uskPosTopRight}" in preamble and r"\fancypagestyle{plain}{\uskPosBottomCenter}" in preamble
    assert "style=authoryear" in preamble and r"\setlength{\parindent}{1.25cm}" in preamble
    assert "LEMBAR PENGESAHAN" in body and "LEMBAR PERNYATAAN BEBAS PLAGIAT" in body and "RINGKASAN" in body
    doc_type = {"tesis.json": "TESIS"}.get(name, "TUGAS AKHIR" if options.get("jenjang") == "diploma" else "SKRIPSI")
    assert doc_type in body


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")
@pytest.mark.parametrize(("name", "options"), FP_CASES[:1] + FP_CASES[2:])
def test_compile_fp(name, options, tmp_path):
    tpl, doc = _fp_case(name, options)
    result = compile_pdf(generate(doc, tpl, REFS, FIX / "assets"), tmp_path / "out.pdf")
    assert result.page_count >= 8
    if os.environ.get("USK_KEEP_PDF"):
        shutil.copy(result.pdf_path, Path(os.environ["USK_KEEP_PDF"]) / f"fp-{name}".replace(".json", ".pdf"))
