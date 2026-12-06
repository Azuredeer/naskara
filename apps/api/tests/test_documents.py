import copy
import io

import pytest
from PIL import Image
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from app.core.config import get_settings
from app.core.enums import AppRole
from app.core.storage import LocalStorage, get_storage
from app.modules.access import service as access
from app.modules.documents.models import BibReference, DocumentCitation
from app.modules.templates import service as tservice
from tests.conftest import settings_for_test
from tests.m3 import approve_all_rules, build_world, login, make_user

D = "/api/v1/documents"


@pytest.fixture
def w(db, client, tmp_path):
    world = build_world(db)
    approve_all_rules(db, world.guideline, world.approver)
    tservice.submit(db, world.version, world.template, world.admin.id, "test")
    from app.modules.templates.schemas import ReviewIn
    tservice.review(db, world.version, world.template, ReviewIn(decision="approve"), world.approver.id)
    tservice.publish(db, world.version, world.template, world.approver.id, "test")
    db.commit()
    client.app.dependency_overrides[get_storage] = lambda: LocalStorage(tmp_path, "test-bucket")
    world.storage_root = tmp_path
    return world


def settings_with(**kw):
    s = settings_for_test()
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def create(client, w, title="Analisis Uji"):
    login(client, w.student)
    r = client.post(D, json={"template_version_id": str(w.version.id), "title": title})
    assert r.status_code == 201, r.text
    return r.json()


def png_bytes(size=(40, 30), **info):
    buf = io.BytesIO()
    img = Image.new("RGB", size, (200, 30, 30))
    from PIL import PngImagePlugin
    meta = PngImagePlugin.PngInfo()
    for k, v in info.items():
        meta.add_text(k, v)
    img.save(buf, "PNG", pnginfo=meta, dpi=(300, 300))
    return buf.getvalue()


def save(client, doc, content, base=None):
    return client.patch(f"{D}/{doc['id']}", json={"base_version": base or doc["head_version"], "content": content})


# --- buat & akses ------------------------------------------------------------------------------------

def test_create_from_published_template(client, w):
    d = create(client, w)
    c = d["content"]
    assert d["head_version"] == 1 and d["template_code"] == "FMIPA-USK-2024-TA-EMPIRIS"
    keys = [s["section_key"] for s in c["sections"]]
    assert keys[:3] == ["abstract_id", "abstract_en", "foreword"] and "chapter_5" in keys and "appendix" not in keys
    ch1 = next(s for s in c["sections"] if s["section_key"] == "chapter_1")
    assert ch1["title"] == "PENDAHULUAN" and ch1["content"]["content"][0]["type"] == "heading"
    assert c["metadata"]["title"] == "Analisis Uji" and c["metadata"]["author"] == "mhs"
    assert c["metadata"]["faculty"] == "Fakultas Matematika dan Ilmu Pengetahuan Alam"
    assert c["template_version_id"] == str(w.version.id)
    revs = client.get(f"{D}/{d['id']}/revisions").json()
    assert [(r["revision_no"], r["reason"]) for r in revs] == [(1, "manual")]


def test_only_published_non_base_templates(client, w, db):
    login(client, w.admin)
    draft = client.post(f"/api/v1/admin/templates/{w.template.id}/versions", json={"version": "0.4.0"}).json()
    login(client, w.student)
    r = client.post(D, json={"template_version_id": draft["version"]["id"]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "template_not_published"


def test_other_users_cannot_see_document(client, w, db):
    d = create(client, w)
    other = make_user(db, "lain@example.ac.id", [(AppRole.student, access.GLOBAL)])
    db.commit()
    login(client, other)
    assert client.get(f"{D}/{d['id']}").status_code == 404
    assert save(client, d, d["content"]).status_code == 404
    assert client.get(f"{D}/{d['id']}/revisions").status_code == 404
    assert client.get(D).json() == []
    login(client, w.admin)  # staf template juga bukan pemilik
    assert client.get(f"{D}/{d['id']}").status_code == 404


def test_template_snapshot_endpoint(client, w):
    d = create(client, w)
    snap = client.get(f"{D}/{d['id']}/template").json()
    assert snap["template"]["status"] == "published" and len(snap["structure"]) == 21


def test_delete_is_soft_and_hidden(client, w):
    d = create(client, w)
    assert client.delete(f"{D}/{d['id']}").status_code == 204
    assert client.get(f"{D}/{d['id']}").status_code == 404
    assert client.get(D).json() == []


# --- autosave ------------------------------------------------------------------------------------------

def test_save_increments_version_and_syncs_title(client, w):
    d = create(client, w)
    c = copy.deepcopy(d["content"])
    c["metadata"]["title"] = "Judul Baru"
    c["template_version_id"] = "palsu"  # diabaikan; ditentukan server
    r = save(client, d, c)
    assert r.status_code == 200 and r.json()["head_version"] == 2
    got = client.get(f"{D}/{d['id']}").json()
    assert got["title"] == "Judul Baru" and got["content"]["template_version_id"] == str(w.version.id)


def test_conflict_returns_server_copy(client, w):
    d = create(client, w)
    c1 = copy.deepcopy(d["content"])
    c1["metadata"]["title"] = "Dari tab A"
    assert save(client, d, c1).status_code == 200
    c2 = copy.deepcopy(d["content"])
    c2["metadata"]["title"] = "Dari tab B"
    r = save(client, d, c2, base=1)
    assert r.status_code == 409 and r.json()["error"]["code"] == "version_conflict"
    details = r.json()["error"]["details"]
    assert details["head_version"] == 2 and details["content"]["metadata"]["title"] == "Dari tab A"


@pytest.mark.parametrize("mutate,needle", [
    (lambda c: c["sections"][3]["content"]["content"].append({"type": "html", "attrs": {"id": "x"}}), "document:"),
    (lambda c: c["sections"][3]["content"]["content"].append(
        {"type": "figure", "attrs": {"id": "f1", "asset_id": "tidak-ada", "caption": "Uji"}}), "tidak-ada"),
    (lambda c: c["sections"][3]["content"]["content"].append(
        {"type": "equation", "attrs": {"id": "e1", "latex_math": r"\input{x}"}}), "e1"),
    (lambda c: c["sections"].append({"id": "t", "section_key": "toc", "content": {"type": "doc", "content": []}}), "toc"),
])
def test_invalid_content_rejected(client, w, mutate, needle):
    d = create(client, w)
    c = copy.deepcopy(d["content"])
    mutate(c)
    r = save(client, d, c)
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_document"
    assert any(needle in e for e in r.json()["error"]["details"])


def test_incomplete_document_saves_but_validation_reports(client, w):
    d = create(client, w)
    v = client.get(f"{D}/{d['id']}/validation").json()
    assert not v["ok"]
    assert any("dean.name" in e for e in v["errors"])          # metadata pengesahan belum diisi
    assert any("masih kosong" in x for x in v["warnings"])     # abstrak dsb. masih kosong
    empty = [i for i in v["issues"] if "masih kosong" in i["message"]]
    assert empty and all(i["severity"] == "warning" and i["section_id"] for i in empty)  # lokasi untuk penyorotan


def test_periodic_revision(client, w):
    d = create(client, w)
    c = copy.deepcopy(d["content"])
    c["metadata"]["title"] = "A"
    assert save(client, d, c).json()["revision_created"] is False  # revisi terakhir < 10 menit
    client.app.dependency_overrides[get_settings] = lambda: settings_with(revision_interval_minutes=0)
    c["metadata"]["title"] = "B"
    assert save(client, d, c, base=2).json()["revision_created"] is True
    assert client.get(f"{D}/{d['id']}/revisions").json()[0]["reason"] == "periodic"


# --- revisi --------------------------------------------------------------------------------------------

def test_manual_revision_dedupes(client, w):
    d = create(client, w)
    a = client.post(f"{D}/{d['id']}/revisions").json()
    b = client.post(f"{D}/{d['id']}/revisions").json()
    assert a["id"] == b["id"] and a["revision_no"] == 1


def test_restore_revision(client, w):
    d = create(client, w)
    rev1 = client.get(f"{D}/{d['id']}/revisions").json()[0]
    c = copy.deepcopy(d["content"])
    c["metadata"]["title"] = "Diubah"
    save(client, d, c)
    assert client.post(f"{D}/{d['id']}/revisions/{rev1['id']}/restore", json={"base_version": 1}).status_code == 409
    r = client.post(f"{D}/{d['id']}/revisions/{rev1['id']}/restore", json={"base_version": 2})
    assert r.status_code == 200 and r.json()["content"]["metadata"]["title"] == "Analisis Uji"
    assert r.json()["head_version"] == 3
    revs = client.get(f"{D}/{d['id']}/revisions").json()
    assert revs[0]["reason"] == "restore"  # keadaan sebelum pemulihan tersimpan
    detail = client.get(f"{D}/{d['id']}/revisions/{revs[0]['id']}").json()
    assert detail["content_json"]["metadata"]["title"] == "Diubah"


def test_revisions_append_only_and_c5(client, w, connection):
    d = create(client, w)
    for stmt in ("UPDATE document_revisions SET reason = 'render'", "DELETE FROM document_revisions"):
        sp = connection.begin_nested()
        with pytest.raises(DBAPIError, match="append-only"):
            connection.execute(text(stmt))
        sp.rollback()
    login(client, w.admin)
    draft = client.post(f"/api/v1/admin/templates/{w.template.id}/versions", json={"version": "0.4.0"}).json()
    with pytest.raises(DBAPIError, match="published"):
        connection.execute(text("UPDATE documents SET template_version_id = :v WHERE id = :d"),
                           {"v": draft["version"]["id"], "d": d["id"]})


# --- aset ------------------------------------------------------------------------------------------------

def test_upload_sanitizes_and_serves_image(client, w):
    d = create(client, w)
    r = client.post(f"{D}/{d['id']}/assets",
                    files={"file": ("grafik.png", png_bytes(Author="rahasia", GPS="1,2"), "image/png")})
    assert r.status_code == 201, r.text
    a = r.json()
    assert (a["width_px"], a["height_px"], a["dpi"], a["mime_type"]) == (40, 30, 300, "image/png")
    f = client.get(f"{D}/{d['id']}/assets/{a['id']}/file")
    assert f.status_code == 200 and f.headers["content-type"] == "image/png"
    img = Image.open(io.BytesIO(f.content))
    assert "Author" not in img.info and "GPS" not in img.info  # metadata dibuang saat re-encode
    files = list(w.storage_root.rglob("*.png"))
    assert len(files) == 1 and "test-bucket" in str(files[0])


def test_upload_rejects_non_image_and_oversize(client, w):
    d = create(client, w)
    r = client.post(f"{D}/{d['id']}/assets", files={"file": ("x.png", b"<script>alert(1)</script>", "image/png")})
    assert r.status_code == 415
    gif = io.BytesIO()
    Image.new("RGB", (5, 5)).save(gif, "GIF")
    assert client.post(f"{D}/{d['id']}/assets", files={"file": ("x.gif", gif.getvalue(), "image/gif")}).status_code == 415
    client.app.dependency_overrides[get_settings] = lambda: settings_with(max_asset_bytes=100)
    assert client.post(f"{D}/{d['id']}/assets", files={"file": ("b.png", png_bytes((200, 200)), "image/png")}).status_code == 413


def test_asset_lifecycle_with_figure(client, w, db):
    d = create(client, w)
    a = client.post(f"{D}/{d['id']}/assets", files={"file": ("g.png", png_bytes(), "image/png")}).json()
    c = copy.deepcopy(d["content"])
    ch = next(s for s in c["sections"] if s["section_key"] == "chapter_2")
    ch["content"]["content"].append({"type": "figure", "attrs": {"id": "fig1", "asset_id": a["id"], "caption": "Grafik"}})
    assert save(client, d, c).status_code == 200
    assert client.get(f"{D}/{d['id']}/assets").json()[0]["in_use"] is True
    r = client.delete(f"{D}/{d['id']}/assets/{a['id']}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "asset_in_use"
    ch["content"]["content"].pop()
    assert save(client, d, c, base=2).status_code == 200
    assert client.delete(f"{D}/{d['id']}/assets/{a['id']}").status_code == 204
    ch["content"]["content"].append({"type": "figure", "attrs": {"id": "fig1", "asset_id": a["id"], "caption": "Grafik"}})
    assert save(client, d, c, base=3).status_code == 422  # aset sudah dihapus

    other = make_user(db, "lain@example.ac.id", [(AppRole.student, access.GLOBAL)])
    db.commit()
    login(client, other)
    assert client.get(f"{D}/{d['id']}/assets/{a['id']}/file").status_code == 404


def test_citation_index_rebuilt(client, w, db):
    d = create(client, w)
    ref = BibReference(owner_id=w.student.id, type="article", title="Uji", authors=[{"family": "Kim"}], year=2002)
    db.add(ref)
    db.commit()
    c = copy.deepcopy(d["content"])
    ch = next(s for s in c["sections"] if s["section_key"] == "chapter_1")
    ch["content"]["content"].append({"type": "paragraph", "attrs": {"id": "pcite"}, "content": [
        {"type": "text", "text": "Menurut "},
        {"type": "citation", "attrs": {"reference_ids": [str(ref.id)], "locator": "hlm. 3"}}]})
    assert save(client, d, c).status_code == 200
    rows = db.scalars(select(DocumentCitation)).all()
    assert [(r.node_id, r.locator) for r in rows] == [("pcite", "hlm. 3")]


def test_document_list_includes_progress(client, w):
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id), "title": "Uji Progres"}).json()
    [item] = [x for x in client.get("/api/v1/documents").json() if x["id"] == d["id"]]
    p = item["progress"]
    assert p["sections_written"] == 0 and p["sections_total"] > 0 and p["data_total"] > 0
    assert 0 <= p["percent"] < 100


def test_upgrade_document_to_newer_template_version(client, w, db):
    """Dokumen pindah ke versi template terbit terbaru; isi tetap, keadaan lama tersimpan sebagai revisi."""
    from app.modules.templates.schemas import NewVersionIn, ReviewIn

    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id), "title": "Uji Pembaruan"}).json()
    assert client.get(f"/api/v1/documents/{d['id']}/template-upgrade").json()["available"] is False

    v2 = tservice.new_version(db, w.template, NewVersionIn(version="9.0.0", based_on_version_id=w.version.id), w.admin.id)
    tservice.submit(db, v2, w.template, w.admin.id, "test")
    tservice.review(db, v2, w.template, ReviewIn(decision="approve"), w.approver.id)
    tservice.publish(db, v2, w.template, w.approver.id, "test")
    db.commit()

    info = client.get(f"/api/v1/documents/{d['id']}/template-upgrade").json()
    assert info == {"available": True, "current_version": w.version.version, "new_version": "9.0.0"}
    stale = client.post(f"/api/v1/documents/{d['id']}/template-upgrade", json={"base_version": d["head_version"] + 5})
    assert stale.status_code == 409
    r = client.post(f"/api/v1/documents/{d['id']}/template-upgrade", json={"base_version": d["head_version"]})
    assert r.status_code == 200, r.text
    up = r.json()
    assert up["template_version_id"] == str(v2.id) and up["content"]["template_version_id"] == str(v2.id)
    assert up["content"]["sections"] == d["content"]["sections"]                     # isi tidak berubah
    assert client.get(f"/api/v1/documents/{d['id']}/template-upgrade").json()["available"] is False
    revs = client.get(f"/api/v1/documents/{d['id']}/revisions").json()
    assert any(rv["reason"] == "migration" for rv in revs)
