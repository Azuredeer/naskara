"""Pipeline render. Test yang mengompilasi PDF butuh TeX Live (lualatex + biber); di container API tanpa
TeX Live test itu dilewati (render sesungguhnya dijalankan worker)."""

import copy
import io
import json
import shutil
import uuid
from pathlib import Path

import pytest
from PIL import Image
from sqlalchemy import select

from app.core.config import get_settings
from app.core.enums import AppRole, JobStatus, ScopeType
from app.core.storage import LocalStorage, get_storage
from app.modules.access import service as access
from app.modules.documents.models import BibReference, Document, DocumentRevision
from app.modules.rendering.models import RenderJob, RenderOutput
from app.modules.templates import service as tservice
from app.modules.templates.schemas import ReviewIn
from tests.conftest import settings_for_test
from tests.m3 import approve_all_rules, build_world, login, make_user

REPO = Path(__file__).resolve().parents[3]
FIX = REPO / "fixtures" / "dummy"
needs_tex = pytest.mark.skipif(shutil.which("lualatex") is None, reason="TeX Live tidak terpasang")


@pytest.fixture
def w(db, client, tmp_path):
    world = build_world(db)
    approve_all_rules(db, world.guideline, world.approver)
    tservice.submit(db, world.version, world.template, world.admin.id, "test")
    tservice.review(db, world.version, world.template, ReviewIn(decision="approve"), world.approver.id)
    tservice.publish(db, world.version, world.template, world.approver.id, "test")
    db.commit()
    storage = LocalStorage(tmp_path, "test-bucket")
    s = settings_for_test()
    s.render_mode = "inline"
    client.app.dependency_overrides[get_storage] = lambda: storage
    client.app.dependency_overrides[get_settings] = lambda: s
    world.storage = storage
    world.settings = s
    return world


def complete_document(client, w, db) -> dict:
    """Dokumen lengkap dari fixture FMIPA: aset & referensi dibuat ulang lalu id-nya dipetakan."""
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    png = io.BytesIO()
    Image.open(FIX / "assets" / "ASSET-001.png").save(png, "PNG")
    asset = client.post(f"/api/v1/documents/{d['id']}/assets", files={"file": ("a.png", png.getvalue(), "image/png")}).json()
    raw = (FIX / "document-fmipa.json").read_text(encoding="utf-8").replace("ASSET-001", asset["id"])
    for ref in json.loads((FIX / "references-fmipa.json").read_text(encoding="utf-8")):
        row = BibReference(owner_id=w.student.id, type=ref["type"], title=ref["title"], authors=ref["authors"],
                           year=ref["year"], container_title=ref.get("journal") or ref.get("booktitle"),
                           publisher=ref.get("publisher") or ref.get("institution"), volume=ref.get("volume"),
                           issue=ref.get("issue"), pages=ref.get("pages"), doi=ref.get("doi"), url=ref.get("url"))
        db.add(row)
        db.flush()
        raw = raw.replace(f'"{ref["id"]}"', f'"{row.id}"')
    db.commit()
    content = json.loads(raw)
    r = client.patch(f"/api/v1/documents/{d['id']}", json={"base_version": d["head_version"], "content": content})
    assert r.status_code == 200, r.text
    return client.get(f"/api/v1/documents/{d['id']}").json()


def test_incomplete_document_cannot_render(client, w):
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    r = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "preview"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "document_incomplete"
    assert any("dean.name" in e for e in r.json()["error"]["details"])


@needs_tex
def test_draft_renders_new_document_with_watermark(client, w, db):
    """Dokumen baru (data & isi belum lengkap) tetap bisa diunduh sebagai draf; final tetap ditolak."""
    from pypdf import PdfReader

    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    r = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft"})
    assert r.status_code == 202, r.text
    job = r.json()
    assert job["status"] == "succeeded", (job.get("error_code"), job.get("error_message"))
    assert job["kind"] == "draft" and job["expires_at"] is not None
    pdf = client.get(f"/api/v1/renders/{job['id']}/pdf")
    text = "".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf.content)).pages[:3])
    assert "belum diisi" in text
    # render draf ulang tanpa perubahan memakai cache; final tetap butuh dokumen lengkap
    again = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft"}).json()
    assert again["id"] == job["id"]
    assert client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "export"}).json()["error"]["code"] == "document_incomplete"


def test_invalid_reference_fails_before_compile(client, w, db):
    d = complete_document(client, w, db)
    ref = db.scalars(select(BibReference)).first()
    ref.doi = "bukan doi"  # melanggar pola reference.schema
    db.commit()
    c = copy.deepcopy(d["content"])
    for s in c["sections"]:
        for n in s["content"]["content"]:
            if n["type"] == "paragraph":
                for i in n.get("content", []):
                    if i["type"] == "citation":
                        i["attrs"]["reference_ids"] = [str(ref.id)]
    client.patch(f"/api/v1/documents/{d['id']}", json={"base_version": d["head_version"], "content": c})
    r = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "preview"})
    assert r.status_code == 202
    job = r.json()
    assert job["status"] == "failed" and job["error_code"] == "REFERENCE_INVALID" and not job["pdf_available"]


@needs_tex
def test_render_preview_cache_and_export(client, w, db):
    from app.cli import seed_assets

    w.settings.storage_backend = "local"
    get_storage.cache_clear()
    import app.core.storage as st
    st.get_storage = lambda: w.storage  # seed_assets memakai get_storage() langsung
    try:
        seed_assets(db)
    finally:
        st.get_storage = get_storage
    db.commit()

    d = complete_document(client, w, db)
    r = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "preview"})
    assert r.status_code == 202, r.text
    job = r.json()
    assert job["status"] == "succeeded", job
    assert job["page_count"] >= 20 and job["pdf_available"] and job["expires_at"] is not None

    pdf = client.get(f"/api/v1/renders/{job['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF") and pdf.headers["content-type"] == "application/pdf"
    assert "inline" in pdf.headers["content-disposition"]

    rev = db.get(DocumentRevision, db.get(RenderJob, uuid.UUID(job["id"])).revision_id)
    assert rev.reason.value == "render"

    # Isi sama -> cache: job yang sama, tidak ada job baru
    again = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "preview"}).json()
    assert again["id"] == job["id"]
    assert len(db.scalars(select(RenderJob)).all()) == 1

    # Ekspor memakai hasil yang sama dan menjadikannya permanen
    export = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "export"}).json()
    assert export["id"] == job["id"] and export["expires_at"] is None
    assert db.scalar(select(RenderOutput)).log_file_id is not None  # log kompilasi disimpan internal

    # Isi berubah -> render baru
    c = copy.deepcopy(client.get(f"/api/v1/documents/{d['id']}").json())
    c["content"]["metadata"]["title"] = "Judul Berubah"
    client.patch(f"/api/v1/documents/{d['id']}", json={"base_version": c["head_version"], "content": c["content"]})
    third = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "preview"}).json()
    assert third["id"] != job["id"] and third["status"] == "succeeded"
    listing = client.get(f"/api/v1/documents/{d['id']}/renders").json()
    assert [j["id"] for j in listing][:2] == [third["id"], job["id"]]

    # Pengguna lain tidak dapat melihat job/PDF
    other = make_user(db, "lain@example.ac.id", [(AppRole.student, access.GLOBAL)])
    db.commit()
    login(client, other)
    assert client.get(f"/api/v1/renders/{job['id']}").status_code == 404
    assert client.get(f"/api/v1/renders/{job['id']}/pdf").status_code == 404


@needs_tex
def test_logo_from_university_asset_used(client, w, db):
    from app.modules.guidelines.files import put_institution_asset
    from app.modules.rendering import service as rservice
    from app.modules.templates.models import Template

    put_institution_asset(db, w.storage, w.settings, scope=access.Scope(ScopeType.university, w.uni.id), asset_key="usk-logo",
                          data=(REPO / "apps/api/seed/assets/usk-logo.jpg").read_bytes(), filename="logo.jpg",
                          actor_id=None)
    db.commit()
    found = rservice.institution_asset(db, db.get(Template, w.template.id), "usk-logo")
    assert found is not None and found[1].mime_type == "image/jpeg"


def test_institution_asset_and_guideline_file_upload(client, w, db):
    login(client, w.admin)
    logo = (REPO / "apps/api/seed/assets/usk-logo.jpg").read_bytes()
    r = client.post("/api/v1/admin/institution-assets",
                    data={"asset_key": "usk-logo", "scope_type": "faculty", "scope_id": str(w.fac.id)},
                    files={"file": ("logo.jpg", logo, "image/jpeg")})
    assert r.status_code == 201, r.text
    assert client.get(f"/api/v1/admin/institution-assets/{r.json()['id']}/file").content[:3] == b"\xff\xd8\xff"
    # scope universitas: admin FMIPA tidak berwenang
    r = client.post("/api/v1/admin/institution-assets",
                    data={"asset_key": "usk-logo", "scope_type": "university", "scope_id": str(w.uni.id)},
                    files={"file": ("logo.jpg", logo, "image/jpeg")})
    assert r.status_code == 403

    # PDF sah satu halaman (folder template/ tidak ada di image); PDF tak terbaca kini ditolak saat unggah.
    from pypdf import PdfWriter

    buf = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    writer.write(buf)
    pdf = buf.getvalue()
    r = client.post(f"/api/v1/admin/guidelines/{w.guideline.id}/file", files={"file": ("p.pdf", pdf, "application/pdf")})
    assert r.status_code == 201 and r.json()["size_bytes"] == len(pdf)
    got = client.get(f"/api/v1/admin/guidelines/{w.guideline.id}/file")
    assert got.status_code == 200 and got.content == pdf
    assert client.get(f"/api/v1/admin/guidelines/{w.guideline.id}").json()["file_id"] == r.json()["file_id"]
    bad = client.post(f"/api/v1/admin/guidelines/{w.guideline.id}/file", files={"file": ("x.pdf", b"bukan pdf", "application/pdf")})
    assert bad.status_code == 415
    login(client, w.student)
    assert client.get(f"/api/v1/admin/guidelines/{w.guideline.id}/file").status_code == 403


def test_documents_table_untouched_by_render_request(client, w, db):
    """Render tidak mengubah head dokumen (hanya membuat revisi). Tanpa TeX Live, job gagal dengan kode
    INTERNAL alih-alih menjatuhkan request."""
    d = complete_document(client, w, db)
    before = db.get(Document, uuid.UUID(d["id"])).head_version
    client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "preview"})
    db.expire_all()
    assert db.get(Document, uuid.UUID(d["id"])).head_version == before
    job = db.scalars(select(RenderJob)).first()
    assert job.status in (JobStatus.succeeded, JobStatus.failed)
    if shutil.which("lualatex") is None:
        assert job.error_code == "INTERNAL"


def test_missing_logo_file_fails_job_with_clear_message(client, w, db):
    """Berkas aset yang hilang dari penyimpanan → job gagal dengan pesan jelas (bukan tertinggal mengantre)."""
    import app.core.storage as st
    from app.cli import seed_assets
    from app.modules.files.models import StoredFile
    from app.modules.guidelines.models import InstitutionAsset
    st.get_storage = lambda: w.storage
    try:
        seed_assets(db)
    finally:
        st.get_storage = get_storage
    db.commit()
    for a in db.scalars(select(InstitutionAsset)):
        w.storage.delete(db.get(StoredFile, a.file_id).storage_key)
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    job = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft"}).json()
    assert job["status"] == "failed" and job["error_code"] == "ASSET_MISSING", job


@needs_tex
def test_second_render_reuses_previous_aux_files(client, w, db):
    """Render kedua setelah mengubah isi memakai berkas bantu render pertama (cukup sedikit putaran)."""
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    first = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft"}).json()
    assert first["status"] == "succeeded", first
    assert w.storage.get(f"render-warm/{d['id']}/{w.version.id}.zip")
    cur = client.get(f"/api/v1/documents/{d['id']}").json()
    content = cur["content"]
    content["sections"][0]["content"]["content"].append({"type": "paragraph", "attrs": {"id": "p-x"}, "content": [{"type": "text", "text": "Tambahan."}]})
    assert client.patch(f"/api/v1/documents/{d['id']}", json={"base_version": cur["head_version"], "content": content}).status_code == 200
    second = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft"}).json()
    assert second["status"] == "succeeded" and second["id"] != first["id"], second


def test_overflow_lines_mapped_to_paragraph_section_or_page():
    from app.modules.rendering.service import locate_overflows

    tex = "\n".join(["% page:approval_page", "x", "% section:s1", "% node:p1", "teks", "% node:p2", "lebar"])
    got = locate_overflows(tex, [(5.2, 2), (3.1, 5), (9.0, 7), (4.0, 7)])
    assert got == [
        {"width_pt": 5.2, "section_id": None, "node_id": None, "page_key": "approval_page"},
        {"width_pt": 3.1, "section_id": "s1", "node_id": "p1", "page_key": None},
        {"width_pt": 9.0, "section_id": "s1", "node_id": "p2", "page_key": None},      # duplikat p2 dibuang
    ]


def test_same_content_render_joins_running_job(client, w, db, monkeypatch):
    """Permintaan kedua untuk isi yang sama saat job masih mengantre tidak membuat job baru."""
    w.settings.render_mode = "celery"     # job tidak langsung dikerjakan
    import app.worker as worker
    calls = []
    monkeypatch.setattr(worker.render_document, "delay", lambda job_id: calls.append(job_id))
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    a = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft"}).json()
    b = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft"}).json()
    assert a["status"] == "queued" and b["id"] == a["id"] and len(calls) == 1


def test_deleting_document_drops_render_cache(client, w):
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    key = f"render-warm/{d['id']}/{w.version.id}.zip"
    w.storage.put(key, b"zip", "application/zip")
    assert client.delete(f"/api/v1/documents/{d['id']}").status_code == 204
    with pytest.raises(FileNotFoundError):
        w.storage.get(key)


def test_prefetch_skipped_while_document_is_rendering(client, w, monkeypatch):
    """Persiapan otomatis tidak menambah render bila dokumen sedang dirender (permintaan pengguna diutamakan)."""
    w.settings.render_mode = "celery"
    import app.worker as worker
    calls = []
    monkeypatch.setattr(worker.render_document, "delay", lambda job_id: calls.append(job_id))
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    preview = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "preview"})
    assert preview.status_code == 422          # dokumen baru belum lengkap: final ditolak
    draft = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft"}).json()
    pre = client.post(f"/api/v1/documents/{d['id']}/renders", json={"kind": "draft", "prefetch": True}).json()
    assert pre["id"] == draft["id"] and len(calls) == 1
