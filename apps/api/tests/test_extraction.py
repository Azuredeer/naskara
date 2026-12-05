"""Ekstraksi otomatis aturan dari dokumen peraturan (Claude API di-mock; tidak ada panggilan jaringan/biaya)."""

import io
import json
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.core.enums import JobStatus, RuleStatus
from app.core.storage import LocalStorage, get_storage
from app.modules.extraction import builder, claude, sources
from app.modules.extraction.claude import ExtractionResult
from app.modules.extraction.models import ExtractionRun, GuidelineSource
from app.modules.extraction.verify import check_quote
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.templates.models import TemplateVersion, TemplateVersionRule
from tests.conftest import settings_for_test
from tests.m3 import build_world, login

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


# --- hasil Claude palsu -----------------------------------------------------------------------

def fake_result(**over) -> dict:
    base = {
        "document": {"title": "Template TA 2024", "issuer": "FMIPA USK", "document_number": None,
                     "issued_on": "2024-10-31", "applies_to": "Laporan TA"},
        "rules": [
            {"key": "approval.heading_font_size", "value_json": '{"amount": 16, "unit": "pt"}', "source_file_index": 0,
             "page": 2, "quote": "Times New Roman 16 pt, center, bold, capital", "confidence": "high", "note": None},
            {"key": "abstract.max_words", "value_json": "250", "source_file_index": 0, "page": 5,
             "quote": "maksimum 250 kata", "confidence": "high", "note": None},
            {"key": "abstract.keywords_min", "value_json": "4", "source_file_index": 0, "page": 3,
             "quote": "Kata kunci terdiri dari 4-6 kata", "confidence": "high", "note": None},
            {"key": "page.margin_left", "value_json": '{"amount": 4, "unit": "cm"}', "source_file_index": 0,
             "page": 1, "quote": "Margin kiri kertas adalah empat sentimeter", "confidence": "medium", "note": None},
            {"key": "typography.font_size", "value_json": '{"amount": 99, "unit": "pt"}', "source_file_index": 0,
             "page": 5, "quote": "Times New Roman 12, justified", "confidence": "high", "note": None},
            {"key": "heading.chapter.font_size", "value_json": '{"amount": 99, "unit": "pt"}', "source_file_index": 0,
             "page": 5, "quote": "Times New Roman 14, center, bold, capital", "confidence": "high", "note": None},
            {"key": "warna.sampul", "value_json": '"biru"', "source_file_index": 0, "page": 1,
             "quote": "Sampul berwarna biru", "confidence": "low", "note": None},
        ],
        "structure": [
            {"key": "title_page", "kind": "generated", "source": "title_page", "render_as": None, "title": None,
             "toc_title": "Halaman Judul", "title_locked": False, "hide_page_number": True, "required": True,
             "repeatable": False, "min": None, "max": None, "min_items": None, "default_headings": [],
             "requires_metadata": ["title", "author", "tidak_ada"],
             "params": [{"name": "doc_type", "text": "TUGAS AKHIR", "lines": []},
                        {"name": "institution_lines", "text": None, "lines": ["{faculty}", "{university}"]}],
             "source_file_index": 0, "page": 1, "quote": "Format Sampul dan Halaman Judul"},
            {"key": "Chapter 1", "kind": "editable", "source": None, "render_as": "chapter", "title": "PENDAHULUAN",
             "toc_title": None, "title_locked": True, "hide_page_number": False, "required": True, "repeatable": False,
             "min": 1, "max": 1, "min_items": None, "default_headings": ["Latar Belakang"], "requires_metadata": [],
             "params": [], "source_file_index": 1, "page": None, "quote": None},
            {"key": "broken", "kind": "editable", "source": None, "render_as": None, "title": "X", "toc_title": None,
             "title_locked": False, "hide_page_number": False, "required": False, "repeatable": False, "min": None,
             "max": None, "min_items": None, "default_headings": [], "requires_metadata": [], "params": [],
             "source_file_index": None, "page": None, "quote": None},
            {"key": "bibliography", "kind": "generated", "source": "bibliography", "render_as": None,
             "title": None, "toc_title": "DAFTAR PUSTAKA", "title_locked": False, "hide_page_number": False,
             "required": True, "repeatable": False, "min": None, "max": None, "min_items": None,
             "default_headings": [], "requires_metadata": [], "params": [], "source_file_index": None,
             "page": None, "quote": None},
        ],
        "issues": [{"title": "Rentang ukuran judul", "description": "Judul pengesahan 16-18 pt.",
                    "proposed_resolution": "Pakai 16 pt", "source_file_index": 0, "page": 2, "quote": "16-18 pt"}],
        "unsupported": [{"description": "Warna sampul biru", "source_file_index": 0, "page": 1, "quote": None}],
    }
    base.update(over)
    return base


class FakeStream:
    def __init__(self, message):
        self.message = message

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.message


class FakeClient:
    def __init__(self, payload: dict | None = None, stop_reason: str = "end_turn", error: Exception | None = None):
        self.calls: list[dict] = []
        self.payload, self.stop_reason, self.error = payload, stop_reason, error
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))

    def _stream(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        usage = SimpleNamespace(input_tokens=120_000, output_tokens=8_000, cache_read_input_tokens=0,
                                cache_creation_input_tokens=0)
        msg = SimpleNamespace(model="claude-opus-5-5", _request_id="req_test", usage=usage,
                              stop_reason=self.stop_reason,
                              content=[SimpleNamespace(type="text", text=json.dumps(self.payload or fake_result()))])
        return FakeStream(msg)


def test_builder_validates_verifies_and_merges(pdf_doc):
    docx = sources.load(1, "template.docx", "template_docx",
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document", make_docx())
    pdf_guideline = sources.SourceDoc(**{**pdf_doc.__dict__, "kind": "guideline_pdf"})
    built = builder.build(ExtractionResult.model_validate(fake_result()), [pdf_guideline, docx])
    rules = {r.rule_key: r for r in built.rules}

    assert rules["approval.heading_font_size"].quote_check == "verified"
    assert rules["abstract.keywords_min"].quote_check == "page_corrected" and rules["abstract.keywords_min"].page == 5
    # kutipan karangan → keyakinan diturunkan dan ditandai
    assert rules["page.margin_left"].quote_check == "not_found" and float(rules["page.margin_left"].confidence) <= 0.3
    # nilai di luar rentang registry → dikosongkan (unknown) dengan alasan
    chapter = rules["heading.chapter.font_size"]
    assert chapter.value is None and chapter.status == RuleStatus.unknown and "Nilai tidak sah" in chapter.note
    # ...kecuali ada bukti sah lain: nilai AI tidak sah digantikan fakta style Word
    assert rules["typography.font_size"].value == {"amount": 12.0, "unit": "pt"}
    assert rules["typography.font_size"].method.value == "document_style"
    # fakta style Word mengisi aturan yang tidak disebut panduan, tanpa AI
    assert rules["typography.line_spacing"].value == 1.5 and rules["typography.line_spacing"].method.value == "document_style"
    # bertentangan dengan panduan tertulis → nilai panduan dipakai + isu
    assert rules["page.margin_left"].value == {"amount": 4, "unit": "cm"}
    assert any("Template Word" in i.description and "page.margin_left" in i.description for i in built.issues)
    # aturan wajib yang tidak ditemukan → kosong, bukan dikarang
    assert rules["page.paper_size"].value == "A4"                        # dari Word
    assert rules["citation.style"].value is None and "Tidak ditemukan" in rules["citation.style"].note
    assert "warna.sampul" not in rules and any("warna.sampul" in i.description for i in built.issues)
    # struktur: kunci dirapikan, bagian tidak lengkap dibuang, metadata tak dikenal disaring
    keys = [s["key"] for s in built.structure]
    assert keys == ["title_page", "chapter_1", "bibliography"]
    assert built.structure[0]["requires_metadata"] == ["title", "author"]
    assert built.structure[0]["params"] == {"doc_type": "TUGAS AKHIR", "institution_lines": ["{faculty}", "{university}"]}
    assert built.summary["rules_from_word_style"] >= 5


def test_claude_request_shape():
    client = FakeClient()
    docs = [sources.load(0, "panduan.pdf", "guideline_pdf", "application/pdf", TEMPLATE_PDF)]
    prompt = claude.instructions(scope_label="USK · FMIPA", document_type="Laporan TA", variant=None, sources=docs)
    result, usage = claude.call_claude(client, docs, [TEMPLATE_PDF], prompt)
    call = client.calls[0]
    assert call["model"] == "claude-opus-5-5" and call["max_tokens"] == 64000
    assert call["betas"] == ["server-side-fallback-2026-07-01"] and call["fallbacks"] == "default"
    assert call["output_config"]["format"]["type"] == "json_schema" and call["output_config"]["effort"] == "high"
    content = call["messages"][0]["content"]
    assert content[0]["type"] == "document" and content[0]["source"]["media_type"] == "application/pdf"
    assert "page.margin_left" in content[-1]["text"]                    # daftar kunci registry ikut dikirim
    assert usage["cost_usd"] == pytest.approx((120_000 * 4 + 8_000 * 20) / 1e6)
    assert result.document.title == "Template TA 2024"


@pytest.mark.parametrize("stop,code", [("refusal", "AI_REFUSED"), ("max_tokens", "AI_TRUNCATED")])
def test_claude_stop_reasons(stop, code):
    docs = [sources.load(0, "p.pdf", "guideline_pdf", "application/pdf", TEMPLATE_PDF)]
    with pytest.raises(claude.ExtractionFailed) as e:
        claude.call_claude(FakeClient(stop_reason=stop), docs, [TEMPLATE_PDF], "x")
    assert e.value.code == code


# --- API ujung ke ujung (inline) --------------------------------------------------------------

@pytest.fixture
def ex(db, client, tmp_path, monkeypatch):
    w = build_world(db)
    s = settings_for_test()
    s.anthropic_api_key, s.extraction_mode = "test-key", "inline"
    storage = LocalStorage(tmp_path, "test-bucket")
    client.app.dependency_overrides[get_settings] = lambda: s
    client.app.dependency_overrides[get_storage] = lambda: storage
    fake = FakeClient()
    monkeypatch.setattr(claude, "client_for", lambda key: fake)
    return SimpleNamespace(w=w, s=s, fake=fake)


def _upload(client, fac_id, files):
    return client.post("/api/v1/admin/guideline-imports", data={
        "title": "Panduan TA FMIPA (uji)", "scope_type": "faculty", "scope_id": str(fac_id),
        "document_type": "undergraduate_thesis", "kinds": [k for k, _, _ in files]},
        files=[("files", (name, data, "application/octet-stream")) for _, name, data in files])


def test_import_creates_guideline_rules_issues_and_draft_template(client, db, ex):
    login(client, ex.w.admin)
    assert client.get("/api/v1/admin/guideline-imports/options").json()["enabled"] is True
    r = _upload(client, ex.w.fac.id, [("guideline_pdf", "panduan.pdf", TEMPLATE_PDF),
                                      ("template_docx", "template.docx", make_docx())])
    assert r.status_code == 202, r.text
    run = r.json()
    assert run["status"] == "succeeded", run
    assert run["cost_usd"] > 0 and run["input_tokens"] == 120_000
    assert run["summary"]["quotes"]["verified"] >= 1 and run["summary"]["sections"] == 3

    g = db.get(Guideline, run["guideline_id"])
    assert g.status.value == "draft" and g.issuer == "FMIPA USK" and str(g.issued_on) == "2024-10-31"
    assert len(db.scalars(select(GuidelineSource).where(GuidelineSource.guideline_id == g.id)).all()) == 2
    rules = {x.rule_key: x for x in db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == g.id))}
    assert rules["approval.heading_font_size"].quote_check == "verified"
    assert rules["approval.heading_font_size"].source_file_id is not None
    assert rules["typography.line_spacing"].extraction_method.value == "document_style"
    assert rules["citation.style"].status == RuleStatus.unknown
    assert db.scalars(select(GuidelineIssue).where(GuidelineIssue.guideline_id == g.id)).first() is not None

    v = db.get(TemplateVersion, run["template_version_id"])
    assert v.status.value == "draft" and [s["key"] for s in v.structure_json] == ["title_page", "chapter_1", "bibliography"]
    tv_rules = db.scalars(select(TemplateVersionRule).where(TemplateVersionRule.template_version_id == v.id)).all()
    assert tv_rules and all(x.guideline_rule_id for x in tv_rules)        # setiap aturan template bersumber pedoman
    # belum boleh terbit: aturan kosong & belum diverifikasi
    r = client.post(f"/api/v1/admin/template-versions/{v.id}/submit", json={"note": "uji"})
    assert r.status_code in (409, 422), r.text

    # dokumen PDF ikut dikirim ke Claude; status job dapat dibaca
    assert ex.fake.calls[0]["messages"][0]["content"][0]["type"] == "document"
    assert client.get(f"/api/v1/admin/extraction-runs/{run['id']}").json()["status"] == "succeeded"


def test_import_permissions_and_validation(client, db, ex):
    login(client, ex.w.student)
    assert _upload(client, ex.w.fac.id, [("guideline_pdf", "p.pdf", TEMPLATE_PDF)]).status_code == 403
    login(client, ex.w.outsider)                                         # approver fakultas lain
    assert _upload(client, ex.w.fac.id, [("guideline_pdf", "p.pdf", TEMPLATE_PDF)]).status_code == 403
    login(client, ex.w.admin)
    r = _upload(client, ex.w.fac.id, [("guideline_pdf", "x.txt", b"halo")])
    assert r.status_code == 422 and r.json()["error"]["code"] == "unsupported_file"
    r = _upload(client, ex.w.fac.id, [("template_docx", "p.pdf", TEMPLATE_PDF)])
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_files"
    r = _upload(client, ex.w.fac.id, [("guideline_pdf", "rusak.pdf", b"%PDF-1.4 rusak")])
    assert r.status_code == 422 and r.json()["error"]["code"] == "unreadable_file"
    assert ex.fake.calls == []                                           # tidak ada biaya untuk berkas rusak

    ex.s.anthropic_api_key = None
    r = _upload(client, ex.w.fac.id, [("guideline_pdf", "p.pdf", TEMPLATE_PDF)])
    assert r.status_code == 503 and r.json()["error"]["code"] == "extraction_disabled"


def test_failed_extraction_can_be_retried(client, db, ex, monkeypatch):
    import anthropic
    import httpx2

    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    failing = FakeClient(error=anthropic.APIConnectionError(request=req))
    monkeypatch.setattr(claude, "client_for", lambda key: failing)
    login(client, ex.w.admin)
    run = _upload(client, ex.w.fac.id, [("guideline_pdf", "p.pdf", TEMPLATE_PDF)]).json()
    assert run["status"] == "failed" and run["error_code"] == "AI_UNAVAILABLE"
    assert db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == run["guideline_id"])).first() is None

    monkeypatch.setattr(claude, "client_for", lambda key: ex.fake)
    r = client.post(f"/api/v1/admin/extraction-runs/{run['id']}/retry")
    assert r.status_code == 202, r.text
    assert r.json()["status"] == "succeeded"
    assert db.get(ExtractionRun, r.json()["id"]).status == JobStatus.succeeded
    assert client.post(f"/api/v1/admin/extraction-runs/{r.json()['id']}/retry").status_code == 409
