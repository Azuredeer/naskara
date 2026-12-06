"""Berkas sumber pedoman (tanpa AI): pembacaan PDF/scan & style .docx, pemeriksaan kutipan."""

import io
import zipfile
from pathlib import Path

import pytest

from app.modules.guidelines import sources
from app.modules.guidelines.quotes import check_quote

REPO = Path(__file__).resolve().parents[3]
TEMPLATE_PDF = (REPO / "template" / "template TA 2024.pdf").read_bytes()
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def make_docx(*, doctype: bool = False) -> bytes:
    doc = (f'<w:document xmlns:w="{W_NS}"><w:body>'
           '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>BAB I PENDAHULUAN</w:t></w:r></w:p>'
           '<w:p><w:r><w:t>Isi naskah diketik 1,5 spasi.</w:t></w:r></w:p>'
           '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
           '<w:pgMar w:top="1701" w:right="1701" w:bottom="1701" w:left="1985"/></w:sectPr>'
           '</w:body></w:document>')
    if doctype:
        doc = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]>' + doc
    styles = (f'<w:styles xmlns:w="{W_NS}"><w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
              '<w:pPr><w:spacing w:after="0" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="709"/>'
              '<w:jc w:val="both"/></w:pPr>'
              '<w:rPr><w:rFonts w:ascii="Times New Roman"/><w:sz w:val="24"/></w:rPr></w:style></w:styles>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", styles)
    return buf.getvalue()


# --- pembacaan berkas -------------------------------------------------------------------------

def test_docx_style_facts_read_without_ai():
    facts, text = sources.read_docx(make_docx())
    f = {x.rule_key: x.value for x in facts}
    assert f["page.margin_left"] == {"amount": 3.5, "unit": "cm"}
    assert f["page.margin_top"] == {"amount": 3.0, "unit": "cm"}
    assert f["page.paper_size"] == "A4" and f["page.orientation"] == "portrait"
    assert f["typography.font_family"] == "TeX Gyre Termes"            # Times New Roman → klon metrik
    assert f["typography.font_size"] == {"amount": 12, "unit": "pt"}
    assert f["typography.line_spacing"] == 1.5
    assert f["paragraph.first_line_indent"] == {"amount": 1.25, "unit": "cm"}
    assert f["paragraph.alignment"] == "justify"
    assert "[Heading1] BAB I PENDAHULUAN" in text


def test_docx_with_dtd_is_rejected_and_broken_files_reported():
    with pytest.raises(sources.SourceError):
        sources.read_docx(make_docx(doctype=True))
    with pytest.raises(sources.SourceError):
        sources.read_docx(b"PK bukan zip")
    with pytest.raises(sources.SourceError):
        sources.read_pdf(b"%PDF-1.4 rusak")


# --- verifikasi kutipan -----------------------------------------------------------------------

@pytest.fixture(scope="module")
def pdf_doc():
    return sources.load(0, "template.pdf", "template_pdf", "application/pdf", TEMPLATE_PDF)


def test_quote_verification(pdf_doc):
    assert check_quote(pdf_doc, 2, "Times New Roman 16 pt, center, bold, capital").status == "verified"
    corrected = check_quote(pdf_doc, 3, "Kata kunci terdiri dari 4-6 kata yang signifikan")
    assert (corrected.status, corrected.page) == ("page_corrected", 5)
    assert check_quote(pdf_doc, 2, "Margin kiri kertas adalah empat sentimeter").status == "not_found"
    # toleran terhadap spasi/baris & huruf besar
    assert check_quote(pdf_doc, 5, "MAKSIMUM   250\nkata").status == "verified"
    scanned = sources.SourceDoc(index=0, filename="scan.pdf", kind="guideline_pdf", mime_type="application/pdf",
                                pages=["", ""], scanned_pages=[1, 2])
    assert check_quote(scanned, 1, "apa saja yang panjang").status == "unverifiable"


def test_quote_with_ellipsis_and_printed_page_offset(pdf_doc):
    # elipsis = bagian yang dilewati: potongan harus ada di halaman yang sama dan berurutan
    assert check_quote(pdf_doc, 2, "PENGESAHAN ... Times New Roman 16 pt").status == "verified"
    assert check_quote(pdf_doc, 2, "TITLE … Lampiran 8. Format Halaman Pengesahan").status == "not_found"  # terbalik
    # nomor halaman tercetak + selisih → halaman fisik berkas
    r = check_quote(pdf_doc, 1, "maksimum 250 kata", page_offset=4)
    assert (r.status, r.page) == ("verified", 5)
