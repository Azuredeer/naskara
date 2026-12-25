import uuid

from sqlalchemy import select

from app.core.enums import AppRole, ScopeType
from app.modules.access import service as access
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User
from tests.conftest import register


def _org(c) -> dict:
    uni = c.post("/api/v1/admin/universities", json={"code": "USK", "name": "Universitas Syiah Kuala"}).json()
    fac = c.post("/api/v1/admin/faculties", json={"university_id": uni["id"], "code": "FMIPA",
                                                   "name": "Fakultas MIPA"}).json()
    dep = c.post("/api/v1/admin/departments", json={"faculty_id": fac["id"], "code": "DEP-A",
                                                     "name": "Departemen A (uji)"}).json()
    sp = c.post("/api/v1/admin/study-programs", json={
        "faculty_id": fac["id"], "department_id": dep["id"], "code": "PRODI-A", "name": "Prodi A (uji)",
        "degree_level": "S1", "degree_title": "Sarjana (uji)"}).json()
    return {"uni": uni, "fac": fac, "dep": dep, "sp": sp}


def test_student_cannot_use_admin_endpoints(client):
    register(client)
    h = {"X-CSRF-Token": client.cookies.get("usk_csrf")}
    assert client.get("/api/v1/admin/users").status_code == 403
    assert client.post("/api/v1/admin/universities", json={"code": "X", "name": "X"}, headers=h).status_code == 403
    assert client.get("/api/v1/admin/audit-logs").status_code == 403


def test_anonymous_gets_401(client):
    assert client.get("/api/v1/org").status_code == 401
    assert client.get("/api/v1/admin/users").status_code == 401


def test_org_crud_and_tree(admin_client):
    o = _org(admin_client)
    tree = admin_client.get("/api/v1/org").json()
    assert [u["code"] for u in tree["universities"]] == ["USK"]
    assert tree["study_programs"][0]["department_id"] == o["dep"]["id"]
    types = [t["code"] for t in admin_client.get("/api/v1/document-types").json()]
    assert types == ["masters_thesis", "undergraduate_thesis", "undergraduate_thesis_proposal"]


def test_duplicate_code_conflict(admin_client):
    admin_client.post("/api/v1/admin/universities", json={"code": "USK", "name": "A"})
    r = admin_client.post("/api/v1/admin/universities", json={"code": "USK", "name": "B"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "duplicate_code"
    # transaksi tetap sehat setelah konflik
    assert admin_client.post("/api/v1/admin/universities", json={"code": "LAIN", "name": "C"}).status_code == 201


def test_department_must_belong_to_faculty(admin_client):
    o = _org(admin_client)
    other = admin_client.post("/api/v1/admin/faculties", json={"university_id": o["uni"]["id"], "code": "FX",
                                                               "name": "Fakultas Lain"}).json()
    r = admin_client.post("/api/v1/admin/study-programs", json={
        "faculty_id": other["id"], "department_id": o["dep"]["id"], "code": "X", "name": "X", "degree_level": "S1"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "department_faculty_mismatch"


def test_grant_scoped_role_and_hierarchy(admin_client, db):
    o = _org(admin_client)
    admin_client.cookies.clear()
    register(admin_client, "dosen@example.ac.id")
    user = db.scalar(select(User).where(User.email == "dosen@example.ac.id"))
    admin_client.cookies.clear()
    from tests.conftest import PASSWORD, csrf_headers
    admin_client.post("/api/v1/auth/login", json={"email": "admin@example.ac.id", "password": PASSWORD})
    admin_client.headers.update(csrf_headers(admin_client))

    r = admin_client.post(f"/api/v1/admin/users/{user.id}/roles",
                          json={"role": "template_admin", "scope_type": "faculty", "scope_id": o["fac"]["id"]})
    assert r.status_code == 201
    fac = access.Scope(ScopeType.faculty, uuid.UUID(o["fac"]["id"]))
    sp = access.Scope(ScopeType.study_program, uuid.UUID(o["sp"]["id"]))
    uni = access.Scope(ScopeType.university, uuid.UUID(o["uni"]["id"]))
    assert access.has_role(db, user.id, {AppRole.template_admin}, fac)
    assert access.has_role(db, user.id, {AppRole.template_admin}, sp)       # fakultas mencakup prodinya
    assert not access.has_role(db, user.id, {AppRole.template_admin}, uni)  # tidak naik ke atas
    assert not access.has_role(db, user.id, {AppRole.template_admin})       # bukan global
    assert not access.has_role(db, user.id, {AppRole.template_approver}, fac)

    dup = admin_client.post(f"/api/v1/admin/users/{user.id}/roles",
                            json={"role": "template_admin", "scope_type": "faculty", "scope_id": o["fac"]["id"]})
    assert dup.status_code == 409

    assert admin_client.delete(f"/api/v1/admin/role-assignments/{r.json()['id']}").status_code == 204
    assert not access.has_role(db, user.id, {AppRole.template_admin}, fac)
    logs = admin_client.get("/api/v1/admin/audit-logs", params={"entity_type": "role_assignment"}).json()
    assert [x["action"] for x in logs] == ["role.revoked", "role.granted"]


def test_invalid_scope_rejected(admin_client, db):
    admin = db.scalar(select(User))
    r = admin_client.post(f"/api/v1/admin/users/{admin.id}/roles",
                          json={"role": "template_admin", "scope_type": "faculty", "scope_id": str(uuid.uuid4())})
    assert r.status_code == 404
    r = admin_client.post(f"/api/v1/admin/users/{admin.id}/roles", json={"role": "reviewer", "scope_type": "faculty"})
    assert r.status_code == 404


def test_cannot_revoke_own_super_admin(admin_client, db):
    me = admin_client.get("/api/v1/auth/me").json()
    sa_role = next(r for r in me["roles"] if r["role"] == "super_admin")
    r = admin_client.delete(f"/api/v1/admin/role-assignments/{sa_role['id']}")
    assert r.status_code == 409


def test_admin_list_users_search(admin_client):
    users = admin_client.get("/api/v1/admin/users", params={"q": "ADMIN"}).json()
    assert [u["user"]["email"] for u in users] == ["admin@example.ac.id"]
    assert any(r["role"] == "super_admin" for r in users[0]["roles"])


def test_org_changes_audited(admin_client, db):
    _org(admin_client)
    actions = set(db.scalars(select(AuditLog.action)))
    assert {"org.university_created", "org.faculty_created", "org.department_created",
            "org.study_program_created"} <= actions
