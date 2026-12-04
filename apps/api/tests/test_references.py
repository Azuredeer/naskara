import copy

import pytest

from app.core.enums import AppRole
from app.modules.access import service as access
from app.modules.templates import service as tservice
from app.modules.templates.schemas import ReviewIn
from tests.m3 import approve_all_rules, build_world, login, make_user

R = "/api/v1/references"
ARTICLE = {"type": "article", "title": "Contoh artikel", "authors": [{"family": "Kim", "given": "J."}], "year": 2002,
           "container_title": "Jurnal Contoh", "volume": "1", "issue": "2", "pages": "10-20",
           "doi": "https://doi.org/10.1234/contoh.2002"}


@pytest.fixture
def w(db, client):
    world = build_world(db)
    approve_all_rules(db, world.guideline, world.approver)
    tservice.submit(db, world.version, world.template, world.admin.id, "test")
    tservice.review(db, world.version, world.template, ReviewIn(decision="approve"), world.approver.id)
    tservice.publish(db, world.version, world.template, world.approver.id, "test")
    db.commit()
    return world


def test_crud_and_doi_normalized(client, w):
    login(client, w.student)
    r = client.post(R, json=ARTICLE)
    assert r.status_code == 201, r.text
    ref = r.json()
    assert ref["doi"] == "10.1234/contoh.2002" and ref["authors"] == [{"family": "Kim", "given": "J."}]
    assert [x["id"] for x in client.get(R, params={"q": "kim"}).json()] == [ref["id"]]
    assert client.get(R, params={"q": "tidakada"}).json() == []
    upd = client.put(f"{R}/{ref['id']}", json={**ARTICLE, "title": "Judul baru"})
    assert upd.status_code == 200 and upd.json()["title"] == "Judul baru"
    dup = client.post(R, json=ARTICLE)
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "duplicate_doi"


@pytest.mark.parametrize("bad,field", [({"pages": "sepuluh"}, "pages"), ({"doi": "bukan-doi"}, "doi"),
                                       ({"url": "javascript:alert(1)"}, "url"), ({"authors": [{"given": "J."}]}, "authors")])
def test_invalid_reference_rejected(client, w, bad, field):
    login(client, w.student)
    r = client.post(R, json={**ARTICLE, **bad})
    assert r.status_code == 422
    assert r.json()["error"]["code"] in ("invalid_reference", "validation_error")


def test_references_private_to_owner(client, w, db):
    login(client, w.student)
    ref = client.post(R, json=ARTICLE).json()
    other = make_user(db, "lain@example.ac.id", [(AppRole.student, access.GLOBAL)])
    db.commit()
    login(client, other)
    assert client.get(R).json() == []
    assert client.get(f"{R}/{ref['id']}").status_code == 404
    assert client.delete(f"{R}/{ref['id']}").status_code == 404


def test_cited_reference_cannot_be_deleted(client, w):
    login(client, w.student)
    ref = client.post(R, json=ARTICLE).json()
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id), "title": "Uji"}).json()
    c = copy.deepcopy(d["content"])
    c["sections"][3]["content"]["content"].append({"type": "paragraph", "attrs": {"id": "pc"}, "content": [
        {"type": "citation", "attrs": {"reference_ids": [ref["id"]], "mode": "narrative"}}]})
    assert client.patch(f"/api/v1/documents/{d['id']}", json={"base_version": 1, "content": c}).status_code == 200
    usage = client.get(f"{R}/{ref['id']}/usage").json()
    assert usage == [{"document_id": d["id"], "title": "Uji", "citations": 1}]
    r = client.delete(f"{R}/{ref['id']}")
    assert r.status_code == 409 and r.json()["error"]["code"] == "reference_in_use"
    c["sections"][3]["content"]["content"].pop()
    client.patch(f"/api/v1/documents/{d['id']}", json={"base_version": 2, "content": c})
    assert client.delete(f"{R}/{ref['id']}").status_code == 204
    assert client.get(R).json() == []


def test_document_numbering(client, w):
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    c = copy.deepcopy(d["content"])
    ch2 = next(s for s in c["sections"] if s["section_key"] == "chapter_2")
    ch2["content"]["content"] = [
        {"type": "heading", "attrs": {"id": "h1", "level": 1}, "content": [{"type": "text", "text": "Teori"}]},
        {"type": "equation", "attrs": {"id": "e1", "latex_math": "a=b"}},
        {"type": "table", "attrs": {"id": "tp", "caption": "", "numbered": False}, "content": [
            {"type": "table_row", "content": [{"type": "table_cell", "content": [{"type": "paragraph", "attrs": {"id": "c1"}}]}]}]},
        {"type": "table", "attrs": {"id": "t1", "caption": "Data"}, "content": [
            {"type": "table_row", "content": [{"type": "table_cell", "content": [{"type": "paragraph", "attrs": {"id": "c2"}}]}]}]},
    ]
    assert client.patch(f"/api/v1/documents/{d['id']}", json={"base_version": 1, "content": c}).status_code == 200
    nums = client.get(f"/api/v1/documents/{d['id']}/numbering").json()
    assert nums["h1"]["label"] == "2.1" and nums["e1"]["label"] == "(2.1)" and nums["t1"]["label"] == "Tabel 2.1"
    assert "tp" not in nums
    assert nums[ch2["id"]]["label"] == "BAB II"


def test_math_check(client, w):
    login(client, w.student)
    assert client.post("/api/v1/math/check", json={"latex": r"\frac{a}{b}"}).json() == {"ok": True, "error": None}
    bad = client.post("/api/v1/math/check", json={"latex": r"\input{/etc/passwd}"}).json()
    assert bad["ok"] is False and "input" in bad["error"]
