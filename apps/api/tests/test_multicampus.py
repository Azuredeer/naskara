"""Multi-kampus: pilih prodi saat daftar/di profil, data dasbor & umpan balik sesuai cakupan admin."""

from dataclasses import dataclass

import pytest

from app.core.enums import AppRole, DegreeLevel, ScopeType
from app.modules.access import service as access
from app.modules.auth.models import User
from app.modules.feedback.models import Feedback
from app.modules.org.models import Faculty, StudyProgram, University
from tests.conftest import PASSWORD, csrf_headers
from tests.m3 import login, make_user


@dataclass
class Campus:
    uni: University
    other_uni: University
    f1: Faculty
    f2: Faculty
    p1: StudyProgram
    p2: StudyProgram
    p_other: StudyProgram


@pytest.fixture
def campus(db) -> Campus:
    uni = University(code="UA", name="Universitas A")
    other = University(code="UB", name="Universitas B")
    db.add_all([uni, other])
    db.flush()
    f1, f2 = Faculty(university_id=uni.id, code="F1", name="Fakultas Satu"), Faculty(university_id=uni.id, code="F2",
                                                                                      name="Fakultas Dua")
    fo = Faculty(university_id=other.id, code="FO", name="Fakultas Lain")
    db.add_all([f1, f2, fo])
    db.flush()
    p1 = StudyProgram(faculty_id=f1.id, code="P1", name="Prodi Satu", degree_level=DegreeLevel.S1)
    p2 = StudyProgram(faculty_id=f2.id, code="P2", name="Prodi Dua", degree_level=DegreeLevel.S1)
    po = StudyProgram(faculty_id=fo.id, code="PO", name="Prodi Lain", degree_level=DegreeLevel.S1)
    db.add_all([p1, p2, po])
    db.commit()
    return Campus(uni, other, f1, f2, p1, p2, po)


def _student(db, email: str, program: StudyProgram | None) -> User:
    u = make_user(db, email, [(AppRole.student, access.GLOBAL)])
    u.study_program_id = program.id if program else None
    db.add(Feedback(user_id=u.id, category="bug", message=f"laporan {email}", context={}))
    db.flush()
    return u


def test_public_org_tree_without_login(client, campus):
    r = client.get("/api/v1/org/public")
    assert r.status_code == 200
    names = {p["name"] for p in r.json()["study_programs"]}
    assert {"Prodi Satu", "Prodi Dua", "Prodi Lain"} <= names


def test_register_with_program_and_update_profile(client, campus, db):
    body = {"email": "baru@kampus-b.ac.id", "password": PASSWORD, "display_name": "Mhs B",
            "study_program_id": str(campus.p_other.id)}
    r = client.post("/api/v1/auth/register", json=body)
    assert r.status_code == 201, r.text
    assert r.json()["user"]["study_program_id"] == str(campus.p_other.id)

    bad = {**body, "email": "x@kampus.ac.id", "study_program_id": "00000000-0000-0000-0000-000000000000"}
    r = client.post("/api/v1/auth/register", json=bad)
    assert r.status_code == 422 and r.json()["error"]["code"] == "study_program_not_found"

    r = client.put("/api/v1/auth/me/profile", headers=csrf_headers(client),
                   json={"display_name": "Mhs B Pindah", "student_id": "123", "study_program_id": str(campus.p1.id)})
    assert r.status_code == 200, r.text
    u = r.json()["user"]
    assert (u["display_name"], u["student_id"], u["study_program_id"]) == ("Mhs B Pindah", "123", str(campus.p1.id))
    r = client.put("/api/v1/auth/me/profile", headers=csrf_headers(client),
                   json={"display_name": "Mhs B Pindah", "study_program_id": None})
    assert r.json()["user"]["study_program_id"] is None


def test_scoped_admin_sees_only_own_faculty(client, campus, db):
    a = _student(db, "a@ua.ac.id", campus.p1)
    b = _student(db, "b@ua.ac.id", campus.p2)
    c = _student(db, "c@tanpa-prodi.ac.id", None)
    fac_admin = make_user(db, "admin-f1@ua.ac.id", [(AppRole.template_admin, access.Scope(ScopeType.faculty, campus.f1.id))])
    uni_approver = make_user(db, "approver@ua.ac.id",
                             [(AppRole.template_approver, access.Scope(ScopeType.university, campus.uni.id))])
    root = make_user(db, "root@platform.id", [(AppRole.super_admin, access.GLOBAL)])
    db.commit()

    login(client, fac_admin)
    scopes = client.get("/api/v1/admin/insight-scopes").json()
    assert scopes == [{"scope_type": "faculty", "scope_id": str(campus.f1.id), "label": "Universitas A · Fakultas Satu"}]
    s = client.get("/api/v1/admin/stats").json()
    assert s["scope"]["label"] == "Universitas A · Fakultas Satu"
    assert s["users"]["total"] == 1 and s["feedback"]["open"] == 1           # hanya mahasiswa a
    fb = client.get("/api/v1/admin/feedback").json()
    assert [f["user_email"] for f in fb] == [a.email] and fb[0]["user_study_program"] == "Prodi Satu"
    # prodi di bawah fakultasnya boleh; fakultas lain / universitas tidak
    assert client.get("/api/v1/admin/stats", params={"scope_type": "study_program", "scope_id": str(campus.p1.id)}).status_code == 200
    for st, sid in (("faculty", campus.f2.id), ("university", campus.uni.id), ("global", None)):
        params = {"scope_type": st} | ({"scope_id": str(sid)} if sid else {})
        assert client.get("/api/v1/admin/stats", params=params).status_code == 403, st
    # mengubah umpan balik di luar cakupan: diperlakukan seperti tidak ada
    b_fb = db.query(Feedback).filter(Feedback.user_id == b.id).one()
    r = client.patch(f"/api/v1/admin/feedback/{b_fb.id}", json={"status": "resolved"})
    assert r.status_code == 404
    a_fb = db.query(Feedback).filter(Feedback.user_id == a.id).one()
    assert client.patch(f"/api/v1/admin/feedback/{a_fb.id}", json={"status": "in_progress"}).status_code == 200

    login(client, uni_approver)
    s = client.get("/api/v1/admin/stats").json()
    assert s["users"]["total"] == 2                                          # a + b (seluruh Universitas A)
    assert {f["user_email"] for f in client.get("/api/v1/admin/feedback").json()} == {a.email, b.email}

    login(client, root)
    assert client.get("/api/v1/admin/insight-scopes").json()[0]["label"] == "Semua kampus"
    emails = {f["user_email"] for f in client.get("/api/v1/admin/feedback").json()}
    assert {a.email, b.email, c.email} <= emails                             # termasuk yang belum memilih prodi
    c_fb = db.query(Feedback).filter(Feedback.user_id == c.id).one()
    assert client.patch(f"/api/v1/admin/feedback/{c_fb.id}", json={"status": "resolved"}).status_code == 200

    login(client, a)
    assert client.get("/api/v1/admin/insight-scopes").json() == []
    assert client.get("/api/v1/admin/stats").status_code == 403
    assert client.get("/api/v1/admin/feedback").status_code == 403
