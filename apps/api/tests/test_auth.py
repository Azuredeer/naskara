from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.enums import UserStatus
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User, UserSession
from tests.conftest import PASSWORD, csrf_headers, register

ME = "/api/v1/auth/me"


def test_register_logs_in_as_student(client):
    body = register(client, student_id="2108107010001")
    assert body["user"]["email"] == "mhs@example.ac.id"
    assert [r["role"] for r in body["roles"]] == ["student"]
    assert body["roles"][0]["scope_type"] == "global"
    assert client.cookies.get("usk_session") and client.cookies.get("usk_csrf")
    assert client.get(ME).json()["user"]["student_id"] == "2108107010001"


def test_session_cookie_is_httponly_and_lax(client):
    r = client.post("/api/v1/auth/register",
                    json={"email": "a@example.ac.id", "password": PASSWORD, "display_name": "A"})
    cookies = r.headers.get_list("set-cookie")
    session = next(c for c in cookies if c.startswith("usk_session="))
    csrf = next(c for c in cookies if c.startswith("usk_csrf="))
    assert "HttpOnly" in session and "samesite=lax" in session.lower()
    assert "HttpOnly" not in csrf  # dibaca frontend untuk header CSRF


def test_token_not_stored_raw(client, db):
    register(client)
    token = client.cookies.get("usk_session")
    assert db.get(UserSession, token) is None  # yang disimpan hanya hash
    assert db.scalar(select(UserSession)).id != token


def test_email_unique_case_insensitive(client):
    register(client, "Mhs@Example.ac.id")
    client.cookies.clear()
    r = client.post("/api/v1/auth/register",
                    json={"email": "mhs@example.AC.ID", "password": PASSWORD, "display_name": "B"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_taken"


def test_weak_password_rejected(client):
    r = client.post("/api/v1/auth/register", json={"email": "x@example.ac.id", "password": "pendek",
                                                    "display_name": "X"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "weak_password"


def test_error_shape_for_schema_validation(client):
    r = client.post("/api/v1/auth/register", json={"email": "bukan-email"})
    err = r.json()["error"]
    assert r.status_code == 422 and err["code"] == "validation_error" and err["details"]


def test_email_domain_allowlist(client):
    from app.core.config import get_settings
    from tests.conftest import settings_for_test

    s = settings_for_test()
    s.allowed_email_domains = ["kampus.ac.id"]
    client.app.dependency_overrides[get_settings] = lambda: s
    r = client.post("/api/v1/auth/register", json={"email": "x@gmail.com", "password": PASSWORD,
                                                    "display_name": "X"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_domain_not_allowed"


def test_login_logout_flow(client):
    register(client)
    client.cookies.clear()
    assert client.get(ME).status_code == 401
    r = client.post("/api/v1/auth/login", json={"email": "MHS@example.ac.id", "password": PASSWORD})
    assert r.status_code == 200
    assert client.get(ME).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=csrf_headers(client)).status_code == 204
    assert client.get(ME).status_code == 401


def test_logout_revokes_server_side(client):
    register(client)
    token = client.cookies.get("usk_session")
    client.post("/api/v1/auth/logout", headers=csrf_headers(client))
    client.cookies.set("usk_session", token)  # cookie lama dipakai ulang
    assert client.get(ME).status_code == 401


def test_wrong_password_generic_error_and_audited(client, db):
    register(client)
    client.cookies.clear()
    wrong = client.post("/api/v1/auth/login", json={"email": "mhs@example.ac.id", "password": "salah-salah-salah"})
    unknown = client.post("/api/v1/auth/login", json={"email": "tidakada@example.ac.id", "password": PASSWORD})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["error"] == unknown.json()["error"]  # tidak membocorkan email terdaftar
    actions = db.scalars(select(AuditLog.action).where(AuditLog.action == "auth.login_failed")).all()
    assert len(actions) == 2


def test_disabled_user_cannot_login_and_session_dies(client, db):
    register(client)
    user = db.scalar(select(User))
    user.status = UserStatus.disabled
    db.commit()
    assert client.get(ME).status_code == 401
    client.cookies.clear()
    r = client.post("/api/v1/auth/login", json={"email": "mhs@example.ac.id", "password": PASSWORD})
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_inactive"


def test_expired_session_rejected(client, db):
    register(client)
    s = db.scalar(select(UserSession))
    s.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    assert client.get(ME).status_code == 401


def test_mutation_requires_csrf(client):
    register(client)
    r = client.post("/api/v1/auth/logout")
    assert r.status_code == 403 and r.json()["error"]["code"] == "csrf_failed"
    r = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": "palsu"})
    assert r.status_code == 403
    assert client.get(ME).status_code == 200  # GET tidak butuh CSRF


def test_foreign_origin_rejected(client):
    r = client.post("/api/v1/auth/login", json={"email": "a@example.ac.id", "password": PASSWORD},
                    headers={"Origin": "https://evil.example"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "origin_not_allowed"


def test_change_password_revokes_other_sessions(client, db):
    register(client)
    other = db.scalar(select(UserSession))
    client.cookies.clear()
    client.post("/api/v1/auth/login", json={"email": "mhs@example.ac.id", "password": PASSWORD})
    r = client.post("/api/v1/auth/change-password", headers=csrf_headers(client),
                    json={"current_password": PASSWORD, "new_password": "password-baru-456"})
    assert r.status_code == 204
    db.refresh(other)
    assert other.revoked_at is not None
    assert client.get(ME).status_code == 200  # sesi saat ini tetap
    client.cookies.clear()
    assert client.post("/api/v1/auth/login", json={"email": "mhs@example.ac.id",
                                                   "password": "password-baru-456"}).status_code == 200


def test_change_password_wrong_current(client):
    register(client)
    r = client.post("/api/v1/auth/change-password", headers=csrf_headers(client),
                    json={"current_password": "salah-salah-salah", "new_password": "password-baru-456"})
    assert r.status_code == 400


def test_json_responses_not_cacheable(client):
    register(client)
    assert client.get(ME).headers["cache-control"] == "no-store"
