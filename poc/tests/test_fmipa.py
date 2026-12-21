"""Template draft FMIPA USK 2024 — Laporan TA (S1) penelitian empiris.

Bagian cepat: validasi template & aturan isi. Bagian `latex`: hasil PDF diukur terhadap
aturan pedoman (halaman sumber di docs/04-pedoman-fmipa-2024.md).
"""

import copy
import json
import shutil

import pdfplumber
import pytest
from pypdf import PdfReader

from awpoc import FIXTURE_DIR, POC_DIR, REPO_ROOT
from awpoc.compiler import compile_pdf
from awpoc.generator import generate
from awpoc.publish import publish_blockers
from awpoc.validate import validate_document, validate_template

TEMPLATE = REPO_ROOT / "template-library" / "fakultas-matematika-dan-ilmu-pengetahuan-alam" / "laporan-ta-empiris.json"
PT_PER_CM = 72 / 2.54


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def tpl():
    return copy.deepcopy(_load(TEMPLATE))


@pytest.fixture
def doc():
    return copy.deepcopy(_load(FIXTURE_DIR / "document-fmipa.json"))


@pytest.fixture
def refs():
    return _load(FIXTURE_DIR / "references-fmipa.json")


def report(doc, tpl, refs):
    return validate_document(doc, tpl, refs, FIXTURE_DIR / "assets")


def chapter(doc, key):
    return next(s for s in doc["sections"] if s["section_key"] == key)


# --- template ---------------------------------------------------------------

def test_template_is_renderable_but_not_publishable(tpl):
    assert validate_template(tpl).ok
    problems = publish_blockers(tpl)
    assert any("berstatus 'extracted'" in p for p in problems)
    assert not any("DUMMY" in p for p in problems)  # bukan dummy, tapi belum diverifikasi


def test_every_rule_has_provenance(tpl):
    for key, rule in tpl["rules"].items():
        src = rule["source"]
        assert src["guideline_rule_id"].startswith("FMIPA-USK-2024-R"), key
        assert src["page"] and src["quote"], key
        assert rule["status"] == "extracted", key


def test_core_values_match_guideline(tpl):
    v = {k: r["value"] for k, r in tpl["rules"].items()}
    assert v["page.paper_size"] == "A4"                                    # hlm. 50
    assert v["page.margin_left"] == {"amount": 3.5, "unit": "cm"}          # hlm. 50
    assert v["page.margin_top"] == v["page.margin_right"] == v["page.margin_bottom"] == {"amount": 3, "unit": "cm"}
    assert v["typography.font_size"] == {"amount": 12, "unit": "pt"}       # hlm. 50
    assert v["citation.style"] == "apa"                                    # hlm. 59
    # Pedoman hlm. 51 menyebut 1,5 spasi; template sengaja mengikuti contoh TA yang diterima dan mencatat alasannya.
    spacing = tpl["rules"]["typography.line_spacing"]
    assert spacing["value"] == 1.3 and "1,5 spasi" in spacing["source"]["quote"]
    assert spacing["source"]["override_reason"]


def test_overrides_keep_guideline_quote(tpl):
    """Setiap nilai yang menyimpang dari pedoman wajib punya alasan; kutipan tetap teks asli pedoman."""
    overridden = {k: r for k, r in tpl["rules"].items() if r["source"].get("override_reason")}
    assert set(overridden) == {"typography.line_spacing", "spacing.chapter_title_after", "spacing.section_before",
                               "bibliography.title"}
    assert overridden["bibliography.title"]["source"]["quote"] == "DAFTAR KEPUSTAKAAN"


def test_template_matches_build_script(tpl):
    """JSON template dihasilkan scripts/build_fmipa_template.py; jangan disunting langsung (jalankan ulang skripnya)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_fmipa", POC_DIR / "scripts" / "build_fmipa_template.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.build() == tpl


# --- aturan isi -------------------------------------------------------------

def test_fixture_valid_without_warnings(doc, tpl, refs):
    r = report(doc, tpl, refs)
    assert r.errors == [] and r.warnings == []


def test_heading_level_3_rejected(doc, tpl, refs):
    chapter(doc, "chapter_2")["content"]["content"].append(
        {"type": "heading", "attrs": {"id": "h-lvl3", "level": 3}, "content": [{"type": "text", "text": "Terlalu dalam"}]})
    assert any("h-lvl3" in e for e in report(doc, tpl, refs).errors)


def test_unnumbered_equation_rejected(doc, tpl, refs):
    chapter(doc, "chapter_2")["content"]["content"].append(
        {"type": "equation", "attrs": {"id": "eq-x", "latex_math": "a=b", "numbered": False}})
    assert any("eq-x" in e and "bernomor" in e for e in report(doc, tpl, refs).errors)


def test_abstract_word_limit_warning(doc, tpl, refs):
    chapter(doc, "abstract_id")["content"]["content"][0]["content"] = [{"type": "text", "text": "kata " * 260}]
    assert any("260 kata" in w for w in report(doc, tpl, refs).warnings)


def test_keyword_count_warning(doc, tpl, refs):
    doc["metadata"]["keywords_id"] = ["satu", "dua"]
    assert any("kata kunci" in w for w in report(doc, tpl, refs).warnings)


def test_caption_trailing_period_warning(doc, tpl, refs):
    chapter(doc, "chapter_3")["content"]["content"][-1]["attrs"]["caption"] = "Diagram alir."
    assert any("tidak boleh diakhiri titik" in w for w in report(doc, tpl, refs).warnings)


def test_missing_approval_metadata_rejected(doc, tpl, refs):
    doc["metadata"]["dean"] = None
    assert any("dean.name" in e for e in report(doc, tpl, refs).errors)


def test_locked_chapter_title_ignored_with_warning(doc, tpl, refs):
    chapter(doc, "chapter_1")["title"] = "Judul Karangan"
    r = report(doc, tpl, refs)
    assert r.ok and any("PENDAHULUAN" in w for w in r.warnings)
    tex = generate(doc, tpl, refs, FIXTURE_DIR / "assets").main_tex
    assert r"\uskChapter{PENDAHULUAN}" in tex and "Judul Karangan" not in tex


def test_float_lists_need_more_than_two_items(doc, tpl, refs):
    tex = generate(doc, tpl, refs, FIXTURE_DIR / "assets").main_tex
    assert r"\uskListOfTables" in tex.split(r"\begin{document}")[1]
    # Hapus satu tabel & satu gambar -> masing-masing tinggal 2 -> daftar tidak dibuat (hlm. 47)
    ch3 = chapter(doc, "chapter_3")["content"]["content"]
    ch3[:] = [n for n in ch3 if n["type"] not in ("table", "figure")]
    for n in chapter(doc, "chapter_4")["content"]["content"]:
        if n["type"] == "paragraph":
            n["content"] = [c for c in n.get("content", []) if c["type"] != "cross_ref"]
    for n in chapter(doc, "chapter_3")["content"]["content"]:
        if n["type"] == "paragraph":
            n["content"] = [c for c in n.get("content", []) if c["type"] != "cross_ref"] or [{"type": "text", "text": "x"}]
    body = generate(doc, tpl, refs, FIXTURE_DIR / "assets").main_tex.split(r"\begin{document}")[1]
    assert r"\uskListOfTables" not in body and r"\uskListOfFigures" not in body


# --- PDF --------------------------------------------------------------------

requires_tex = pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")


@pytest.fixture(scope="module")
def pdf(tmp_path_factory):
    src = generate(_load(FIXTURE_DIR / "document-fmipa.json"), _load(TEMPLATE),
                   _load(FIXTURE_DIR / "references-fmipa.json"), FIXTURE_DIR / "assets")
    return compile_pdf(src, tmp_path_factory.mktemp("fmipa") / "fmipa.pdf").pdf_path


def _pages(path):
    with pdfplumber.open(path) as p:
        return [(pg.extract_text() or "", pg.extract_words(), pg.width, pg.height) for pg in p.pages]


def _squash(s):
    return "".join(s.split())


def _page_number(words, height):
    """Kata terakhir di area bawah halaman (di bawah margin bawah) = nomor halaman."""
    foot = [w for w in words if w["top"] > height - 3 * PT_PER_CM]
    return foot[-1] if foot else None


def _find(pages, needle):
    return next(i for i, (t, *_ ) in enumerate(pages) if needle in _squash(t))


@pytest.mark.latex
@requires_tex
def test_a4(pdf):
    for page in PdfReader(str(pdf)).pages:
        assert float(page.mediabox.width) == pytest.approx(21.0 * PT_PER_CM, abs=0.5)
        assert float(page.mediabox.height) == pytest.approx(29.7 * PT_PER_CM, abs=0.5)


@pytest.mark.latex
@requires_tex
def test_margins_body_page(pdf):
    pages = _pages(pdf)
    text, words, w, h = pages[_find(pages, "1.1LATARBELAKANG")]
    body = [x for x in words if 3 * PT_PER_CM - 2 < x["top"] < h - 3 * PT_PER_CM]
    assert min(x["x0"] for x in body) == pytest.approx(3.5 * PT_PER_CM, abs=1.5)   # kiri 3,5 cm
    assert max(x["x1"] for x in body) == pytest.approx(w - 3 * PT_PER_CM, abs=1.5)  # kanan 3 cm (justify)


@pytest.mark.latex
@requires_tex
def test_page_numbers(pdf):
    pages = _pages(pdf)
    # Halaman judul & pengesahan: dihitung tetapi nomor tidak dicetak (hlm. 45-46)
    for i in (0, 1):
        assert _page_number(pages[i][1], pages[i][3]) is None
    # Bagian pembuka: romawi, tengah bawah (hlm. 51)
    t, words, w, h = pages[_find(pages, "DAFTARISI")]
    num = _page_number(words, h)
    text_center = (3.5 * PT_PER_CM + (w - 3 * PT_PER_CM)) / 2  # tengah area teks, seperti Word
    assert num["text"] in ("vii", "viii") and (num["x0"] + num["x1"]) / 2 == pytest.approx(text_center, abs=2)
    # Isi: arab, kanan bawah, footer 2 cm (hlm. 51)
    t, words, w, h = pages[_find(pages, "1.1LATARBELAKANG")]  # halaman bab, bukan daftar isi
    num = _page_number(words, h)
    assert num["text"] == "1"
    assert num["x1"] == pytest.approx(w - 3 * PT_PER_CM, abs=1.5)
    assert (h - num["bottom"]) / PT_PER_CM == pytest.approx(2.0, abs=0.25)


@pytest.mark.latex
@requires_tex
def test_structure_and_labels(pdf):
    full = _squash(" ".join(t for t, *_ in _pages(pdf)))
    for s in ["PENGESAHAN", "PERNYATAANBEBASPLAGIASI", "ABSTRAK", "ABSTRACT", "KATAPENGANTAR", "DAFTARISI",
              "DAFTARTABEL", "DAFTARGAMBAR", "DAFTARLAMPIRAN", "BABIPENDAHULUAN", "BABVKESIMPULANDANSARAN",
              "DAFTARPUSTAKA", "Lampiran1.DataMentahPengamatan", "BIODATA"]:
        assert s in full, s
    assert "2.1LANDASANTEORI" in full                     # subjudul kapital (hlm. 52)
    assert "Tabel2.1.Ringkasan" in full                    # "Tabel 2.1." (hlm. 54)
    assert "Gambar2.1.Kerangka" in full                    # "Gambar 2.1." (hlm. 56)
    assert "(2.1)" in full                                 # nomor persamaan per bab (hlm. 59)
    assert "Katakunci:" in full and "Keywords:" in full


@pytest.mark.latex
@requires_tex
def test_citations_apa_with_and(pdf):
    full = _squash(" ".join(t for t, *_ in _pages(pdf)))
    assert "(KimandLee,2002)" in full                      # hlm. 54
    assert "(Milleretal.,2002)" in full                    # hlm. 54
    assert "Kim(2002)" in full                             # naratif, hlm. 53
    assert "Kim,J.,&Lee,S.(2002).Contohartikelduapenulis.JurnalContoh,1(2),10–20." in full  # APA, hlm. 59
    assert "??" not in full


@pytest.mark.latex
@requires_tex
def test_long_table_repeats_header(pdf):
    pages = _pages(pdf)
    with_header = [i for i, (t, *_ ) in enumerate(pages) if "Kodesampel" in _squash(t)]
    assert len(with_header) >= 2  # judul kolom diulang di halaman lanjutan (hlm. 56)


@pytest.mark.latex
@requires_tex
def test_draft_marker_on_every_page(pdf):
    for t, *_ in _pages(pdf):
        assert "BELUMDIVERIFIKASI" in _squash(t)
