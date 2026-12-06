"""Penyusunan template manual dari peraturan kampus (tanpa AI): berkas sumber, kutipan, usulan Word, template."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.core.storage import LocalStorage, get_storage
from app.modules.guidelines.models import Guideline, GuidelineSource
from app.modules.templates.models import TemplateVersion, TemplateVersionRule
from tests.m3 import build_world, login
from tests.test_guideline_sources import make_docx

REPO = Path(__file__).resolve().parents[3]
PDF = (REPO / "template" / "template TA 2024.pdf").read_bytes()
A = "/api/v1/admin"


@pytest.fixture
def wa(db, client, tmp_path):
    w = build_world(db)
    storage = LocalStorage(tmp_path, "test-bucket")
    client.app.dependency_overrides[get_storage] = lambda: storage
    login(client, w.admin)
    g = client.post(f"{A}/guidelines", json={"scope_type": "faculty", "scope_id": str(w.fac.id),
                                              "code": "FMIPA-PRODI-UJI", "title": "Peraturan Prodi Uji"}).json()
    return SimpleNamespace(w=w, g=g, storage=storage)


def _src(client, gid, kind, name, data):
    return client.post(f"{A}/guidelines/{gid}/sources", data={"kind": kind},
                       files={"file": (name, data, "application/octet-stream")})


def test_sources_upload_list_download_and_validation(client, db, wa):
    gid = wa.g["id"]
    pdf = _src(client, gid, "guideline_pdf", "peraturan.pdf", PDF)
    assert pdf.status_code == 201, pdf.text
    assert pdf.json()["page_count"] == 12 and pdf.json()["scanned_pages"] == 0
    docx = _src(client, gid, "template_docx", "template.docx", make_docx())
    assert docx.status_code == 201, docx.text
    listed = client.get(f"{A}/guidelines/{gid}/sources").json()
    assert [s["kind"] for s in listed] == ["guideline_pdf", "template_docx"] and listed[0]["position"] == 1
    # PDF panduan pertama menjadi PDF utama pedoman
    assert db.get(Guideline, gid).file_id is not None
    f = client.get(f"{A}/guideline-sources/{pdf.json()['id']}/file")
    assert f.status_code == 200 and f.content.startswith(b"%PDF") and "inline" in f.headers["content-disposition"]

    assert _src(client, gid, "template_docx", "x.pdf", PDF).json()["error"]["code"] == "kind_mismatch"
    assert _src(client, gid, "guideline_pdf", "x.txt", b"halo").status_code == 415
    assert _src(client, gid, "guideline_pdf", "r.pdf", b"%PDF-1.4 rusak").json()["error"]["code"] == "unreadable_file"

    login(client, wa.w.approver)                      # approver boleh melihat, tidak boleh mengunggah
    assert client.get(f"{A}/guidelines/{gid}/sources").status_code == 200
    assert _src(client, gid, "guideline_pdf", "p.pdf", PDF).status_code == 403
    login(client, wa.w.student)
    assert client.get(f"{A}/guideline-sources/{pdf.json()['id']}/file").status_code == 404


def test_rule_quote_is_checked_against_pdf_text(client, db, wa):
    gid = wa.g["id"]
    file_id = _src(client, gid, "guideline_pdf", "peraturan.pdf", PDF).json()["file_id"]

    def rule(key, value, page, quote):
        return client.post(f"{A}/guidelines/{gid}/rules", json={
            "rule_key": key, "candidate_value": value, "source_page": page, "source_quote": quote,
            "source_file_id": file_id})

    ok = rule("approval.heading_font_size", {"amount": 16, "unit": "pt"}, 2,
              "Times New Roman 16 pt, center, bold, capital")
    assert ok.status_code == 201, ok.text
    assert ok.json()["quote_check"] == "verified" and ok.json()["source_file_id"] == file_id
    moved = rule("abstract.max_words", 250, 3, "maksimum 250 kata")
    assert (moved.json()["quote_check"], moved.json()["source_page"]) == ("page_corrected", 5)
    bad = rule("abstract.keywords_min", 4, 5, "kata kunci minimal sembilan buah")
    assert bad.json()["quote_check"] == "not_found"
    # perbaikan kutipan → diperiksa ulang
    fixed = client.patch(f"{A}/guideline-rules/{bad.json()['id']}",
                         json={"source_quote": "Kata kunci terdiri dari 4-6 kata", "source_page": 5})
    assert fixed.json()["quote_check"] == "verified"

    # pemeriksaan langsung untuk form
    live = client.post(f"{A}/guidelines/{gid}/check-quote",
                       json={"source_file_id": file_id, "page": 2, "quote": "dimulai 2 spasi dari margin atas"})
    assert live.json() == {"status": "verified", "page": 2}

    # berkas milik pedoman lain tidak boleh dijadikan sumber
    other = client.post(f"{A}/guidelines", json={"scope_type": "faculty", "scope_id": str(wa.w.fac.id),
                                                  "code": "LAIN-UJI", "title": "Lain"}).json()
    foreign = _src(client, other["id"], "guideline_pdf", "lain.pdf", PDF).json()["file_id"]
    r = client.post(f"{A}/guidelines/{gid}/rules", json={"rule_key": "page.margin_top", "candidate_value":
                                                          {"amount": 3, "unit": "cm"}, "source_file_id": foreign,
                                                          "source_page": 1, "source_quote": "Lampiran 7"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_source_file"


def test_word_suggestions_and_source_deletion(client, db, wa):
    gid = wa.g["id"]
    docx = _src(client, gid, "template_docx", "template.docx", make_docx()).json()
    sugg = {s["rule_key"]: s for s in client.get(f"{A}/guideline-sources/{docx['id']}/word-suggestions").json()}
    assert sugg["page.margin_left"]["value"] == {"amount": 3.5, "unit": "cm"}
    assert "margin left 3.5 cm" in sugg["page.margin_left"]["evidence"]
    assert sugg["typography.line_spacing"]["existing_rule_id"] is None

    # "Pakai" usulan = aturan bermetode document_style bersumber berkas Word
    used = client.post(f"{A}/guidelines/{gid}/rules", json={
        "rule_key": "page.margin_left", "candidate_value": sugg["page.margin_left"]["value"],
        "source_quote": sugg["page.margin_left"]["evidence"], "extraction_method": "document_style",
        "source_file_id": docx["file_id"]})
    assert used.status_code == 201, used.text
    assert used.json()["quote_check"] == "document_style"
    again = {s["rule_key"]: s for s in client.get(f"{A}/guideline-sources/{docx['id']}/word-suggestions").json()}
    assert again["page.margin_left"]["same_as_existing"] is True

    # berkas yang menjadi sumber aturan tidak dapat dihapus
    assert client.delete(f"{A}/guideline-sources/{docx['id']}").status_code == 409
    pdf = _src(client, gid, "guideline_pdf", "p.pdf", PDF).json()
    assert client.delete(f"{A}/guideline-sources/{pdf['id']}").status_code == 204
    assert db.get(GuidelineSource, pdf["id"]) is None
    # PDF bukan template Word
    assert client.get(f"{A}/guideline-sources/{docx['id']}/word-suggestions").status_code == 200


def test_legacy_guideline_file_upload_also_registers_source(client, db, wa):
    r = client.post(f"{A}/guidelines/{wa.g['id']}/file", files={"file": ("pedoman.pdf", PDF, "application/pdf")})
    assert r.status_code == 201, r.text
    listed = client.get(f"{A}/guidelines/{wa.g['id']}/sources").json()
    assert len(listed) == 1 and listed[0]["file_id"] == r.json()["file_id"]


def test_rule_help_and_section_catalog(client, wa):
    h = client.get(f"{A}/rule-help").json()
    groups = {g["id"]: g for g in h["groups"]}
    assert "page.margin_left" in groups["page"]["keys"] and groups["page"]["label"] == "Halaman & margin"
    assert sum(len(g["keys"]) for g in h["groups"]) == len(h["descriptions"]) == 85
    assert h["descriptions"]["typography.line_spacing"].startswith("Jarak baris")
    assert "supervisors.0.name" in h["metadata_fields"]
    cat = {c["type"]: c for c in client.get("/api/v1/templates/section-catalog").json()}
    assert cat["title_page"]["item"]["params"]["logo_asset"] == "logo"
    assert "{faculty}" in cat["title_page"]["item"]["params"]["institution_lines"]   # tidak terkunci ke satu kampus


def test_template_from_guideline_copies_skeleton_and_links_rules(client, db, wa):
    gid = wa.g["id"]
    file_id = _src(client, gid, "guideline_pdf", "peraturan.pdf", PDF).json()["file_id"]
    client.post(f"{A}/guidelines/{gid}/rules", json={
        "rule_key": "abstract.max_words", "candidate_value": 250, "source_page": 5,
        "source_quote": "maksimum 250 kata", "source_file_id": file_id})

    # salin kerangka dari template FMIPA (seed)
    r = client.post(f"{A}/templates/from-guideline", json={
        "guideline_id": gid, "name": "Skripsi Prodi Uji", "document_type": "undergraduate_thesis",
        "copy_structure_from_version_id": str(wa.w.version.id)})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["link"]["linked"] == ["abstract.max_words"]
    v = db.get(TemplateVersion, body["detail"]["version"]["id"])
    fmipa_keys = [s["key"] for s in wa.w.version.structure_json]
    assert [s["key"] for s in v.structure_json] == fmipa_keys
    assert all("source_ref" not in s for s in v.structure_json)            # rujukan halaman FMIPA dihapus
    rows = db.scalars(select(TemplateVersionRule).where(TemplateVersionRule.template_version_id == v.id)).all()
    assert [(x.rule_key, x.value) for x in rows] == [("abstract.max_words", 250)]
    assert all(x.guideline_rule_id for x in rows)

    # aturan baru di pedoman → tautkan; yang sudah bersumber tidak ditimpa tanpa overwrite
    client.post(f"{A}/guidelines/{gid}/rules", json={
        "rule_key": "approval.heading_font_size", "candidate_value": {"amount": 16, "unit": "pt"}, "source_page": 2,
        "source_quote": "Times New Roman 16 pt", "source_file_id": file_id})
    link = client.post(f"{A}/template-versions/{v.id}/link-guideline", json={"guideline_id": gid}).json()
    assert link == {"linked": ["approval.heading_font_size"], "skipped": ["abstract.max_words"]}

    # tanpa salinan: kerangka minimum yang dilengkapi admin
    r = client.post(f"{A}/templates/from-guideline", json={
        "guideline_id": gid, "name": "Proposal Prodi Uji", "document_type": "undergraduate_thesis_proposal"})
    assert r.status_code == 201, r.text
    keys = [s["key"] for s in db.get(TemplateVersion, r.json()["detail"]["version"]["id"]).structure_json]
    assert keys == ["title_page", "approval_page", "toc", "chapter_1", "bibliography"]

    login(client, wa.w.approver)
    r = client.post(f"{A}/templates/from-guideline", json={"guideline_id": gid, "name": "X",
                                                           "document_type": "undergraduate_thesis"})
    assert r.status_code == 403


def test_link_existing_rules_to_uploaded_pdf(client, db, wa):
    gid = wa.g["id"]
    # aturan lama tanpa berkas sumber (seperti data awal FMIPA)
    for key, value, page, quote in [
        ("approval.heading_font_size", {"amount": 16, "unit": "pt"}, 2, "Times New Roman 16 pt, center, bold, capital"),
        ("abstract.max_words", 250, 3, "maksimum 250 kata"),
        ("abstract.keywords_min", 4, 5, "kata kunci minimal sembilan buah"),
    ]:
        assert client.post(f"{A}/guidelines/{gid}/rules", json={"rule_key": key, "candidate_value": value,
                                                                 "source_page": page, "source_quote": quote}).status_code == 201
    no_quote = client.post(f"{A}/guidelines/{gid}/rules", json={"rule_key": "page.margin_top",
                                                                 "candidate_value": {"amount": 3, "unit": "cm"}}).json()
    login(client, wa.w.approver)
    rules = {r["rule_key"]: r for r in client.get(f"{A}/guidelines/{gid}/rules").json()}
    client.post(f"{A}/guideline-rules/{rules['approval.heading_font_size']['id']}/decision", json={"action": "verify"})
    login(client, wa.w.admin)

    src = _src(client, gid, "guideline_pdf", "peraturan.pdf", PDF).json()
    r = client.post(f"{A}/guideline-sources/{src['id']}/link-rules")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["checked"] == 3                                           # aturan tanpa kutipan dilewati
    assert body["counts"]["verified"] == 1 and body["counts"]["page_corrected"] == 1
    assert body["counts"]["not_found"] == 1
    assert body["corrected"][0]["rule_key"] == "abstract.max_words" and body["corrected"][0]["to"] == 5
    assert body["not_found"][0]["rule_key"] == "abstract.keywords_min"

    after = {x["rule_key"]: x for x in client.get(f"{A}/guidelines/{gid}/rules").json()}
    assert after["approval.heading_font_size"]["status"] == "verified"    # verifikasi tidak dibatalkan
    assert after["approval.heading_font_size"]["source_file_id"] == src["file_id"]
    assert after["abstract.max_words"]["source_page"] == 5
    assert after["page.margin_top"]["source_file_id"] is None and no_quote["quote_check"] is None
    # dijalankan ulang: tidak ada lagi aturan tanpa berkas
    assert client.post(f"{A}/guideline-sources/{src['id']}/link-rules").json()["checked"] == 0
    # template Word tidak dapat dipakai memeriksa kutipan; approver tidak boleh menautkan
    docx = _src(client, gid, "template_docx", "t.docx", make_docx()).json()
    assert client.post(f"{A}/guideline-sources/{docx['id']}/link-rules").status_code == 422
    login(client, wa.w.approver)
    assert client.post(f"{A}/guideline-sources/{src['id']}/link-rules").status_code == 403
