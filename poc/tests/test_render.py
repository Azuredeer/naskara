"""Uji end-to-end JSON -> LaTeX -> PDF (lambat; butuh TeX Live). Jalankan: pytest -m latex"""

import json
import shutil

import pdfplumber
import pytest
from pypdf import PdfReader

from awpoc import FIXTURE_DIR
from awpoc.compiler import RenderError, compile_pdf
from awpoc.generator import generate

pytestmark = [
    pytest.mark.latex,
    pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang"),
]

PT_PER_CM = 72 / 2.54


def _load(name):
    return json.loads((FIXTURE_DIR / name).read_text(encoding="utf-8"))


def _render(template_name, out_dir):
    src = generate(_load("document.json"), _load(template_name), _load("references.json"), FIXTURE_DIR / "assets")
    return compile_pdf(src, out_dir / f"{template_name}.pdf")


@pytest.fixture(scope="module")
def pdfs(tmp_path_factory):
    out = tmp_path_factory.mktemp("render")
    return {"a": _render("template-a.json", out), "b": _render("template-b.json", out)}


def _text(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        return [p.extract_text() or "" for p in pdf.pages]


def _squash(s):
    """pdfplumber kadang membuang spasi antarkata pada teks rata kanan-kiri."""
    return "".join(s.split())


def _page_index(pages, needle):
    return next(i for i, t in enumerate(pages) if needle in t)


def _fonts(pdf_path):
    names = set()
    for page in PdfReader(str(pdf_path)).pages:
        fonts = page.get("/Resources", {}).get("/Font", {})
        for f in fonts.values():
            names.add(str(f.get_object()["/BaseFont"]))
    return names


@pytest.mark.parametrize("key,w_cm,h_cm", [("a", 21.0, 29.7), ("b", 21.59, 27.94)])
def test_paper_size(pdfs, key, w_cm, h_cm):
    for page in PdfReader(str(pdfs[key].pdf_path)).pages:
        assert float(page.mediabox.width) == pytest.approx(w_cm * PT_PER_CM, abs=0.5)
        assert float(page.mediabox.height) == pytest.approx(h_cm * PT_PER_CM, abs=0.5)


@pytest.mark.parametrize("key,left_cm,right_cm", [("a", 4.0, 3.0), ("b", 2.5, 2.5)])
def test_margins_measured_from_pdf(pdfs, key, left_cm, right_cm):
    """Margin kiri diukur dari posisi karakter; margin kanan tidak boleh dilanggar."""
    with pdfplumber.open(pdfs[key].pdf_path) as pdf:
        i = _page_index([p.extract_text() or "" for p in pdf.pages], "Pendahuluan")
        page = pdf.pages[i]
        body_chars = [c for c in page.chars if 1.5 * PT_PER_CM < c["top"] < page.height * 0.8]  # abaikan penanda dummy, footnote, nomor halaman
        x0 = min(c["x0"] for c in body_chars)
        x1 = max(c["x1"] for c in body_chars)
        assert x0 == pytest.approx(left_cm * PT_PER_CM, abs=1.5)
        assert x1 <= page.width - right_cm * PT_PER_CM + 10  # toleransi overfull kecil


@pytest.mark.parametrize("key,font", [("a", "TeXGyreTermes"), ("b", "TeXGyrePagella")])
def test_font_embedded(pdfs, key, font):
    assert any(font in n for n in _fonts(pdfs[key].pdf_path))


def test_structure_and_labels_follow_config(pdfs):
    a, b = _text(pdfs["a"].pdf_path), _text(pdfs["b"].pdf_path)
    full_a, full_b = _squash("\n".join(a)), _squash("\n".join(b))
    for s in ["DAFTAR ISI", "DAFTAR GAMBAR", "DAFTAR TABEL", "BAB I", "BAB II", "DAFTAR PUSTAKA", "LAMPIRAN A"]:
        assert _squash(s) in full_a, s
    for s in ["CONTENTS", "LIST OF FIGURES", "LIST OF TABLES", "CHAPTER 1", "CHAPTER 2", "REFERENCES", "APPENDIX A"]:
        assert _squash(s) in full_b, s
    # Penomoran per bab vs berkelanjutan
    assert "Gambar2.1" in full_a and "Tabel2.1" in full_a and "(2.1)" in full_a
    assert "Figure1" in full_b and "Table1" in full_b and "(1)" in full_b
    # Halaman awal romawi, isi arab (template A)
    assert a[_page_index(a, "DAFTAR ISI")].strip().endswith(("ii", "iii"))
    assert a[_page_index(a, "BAB I")].strip().endswith("1")


def test_citations_resolved(pdfs):
    full_a = _squash("\n".join(_text(pdfs["a"].pdf_path)))
    full_b = _squash("\n".join(_text(pdfs["b"].pdf_path)))
    assert "Lamport1994" in full_a and "??" not in full_a and "??" not in full_b
    assert "[1]" in full_b or "[2]" in full_b
    assert "MittelbachdanGoossens" in full_a  # string bibliografi bahasa Indonesia (indonesian.lbx)
    assert "diakses" in full_a
    assert "MittelbachandGoossens" in full_b


def test_injection_rendered_as_text(pdfs):
    full = _squash(" ".join(_text(pdfs["a"].pdf_path))).replace("-", "")  # hapus tanda pemenggalan
    assert "\\input{/etc/passwd}" in full
    assert "\\directlua{os.exit()}" in full


def test_render_is_reasonably_fast(pdfs):
    for r in pdfs.values():
        assert r.seconds < 120


def test_timeout_reported_as_user_error(tmp_path):
    src = generate(_load("document.json"), _load("template-a.json"), _load("references.json"), FIXTURE_DIR / "assets")
    with pytest.raises(RenderError) as exc:
        compile_pdf(src, tmp_path / "x.pdf", step_timeout=0.2)
    assert exc.value.code == "RENDER_TIMEOUT"
    assert "\\" not in exc.value.user_message and "tmp" not in exc.value.user_message.lower()


def test_engine_allowlist(tmp_path):
    src = generate(_load("document.json"), _load("template-a.json"), _load("references.json"), FIXTURE_DIR / "assets")
    with pytest.raises(ValueError):
        compile_pdf(src, tmp_path / "x.pdf", engine="pdflatex --shell-escape")


def test_pdf_is_byte_identical_across_renders(pdfs, tmp_path):
    """LuaLaTeX + SOURCE_DATE_EPOCH + trailer ID dari hash konten -> PDF reproducible (untuk cache)."""
    again = _render("template-a.json", tmp_path)
    assert again.pdf_path.read_bytes() == pdfs["a"].pdf_path.read_bytes()
