"""M8a: reset password lewat email, reset oleh admin, wajib ganti password, konfigurasi produksi."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core import mailer
from app.core.config import Settings
from app.modules.auth.models import PasswordResetToken
from tests.conftest import PASSWORD, csrf_headers, register

NEW_PASSWORD = "password-baru-yang-panjang"
A = "/api/v1/auth"


@pytest.fixture(autouse=True)
def _outbox():
    mailer.OUTBOX.clear()
    yield
    mailer.OUTBOX.clear()


def _token_from_mail() -> str:
    assert len(mailer.OUTBOX) == 1, mailer.OUTBOX
    m = re.search(r"/reset-password#token=([\w-]+)", mailer.OUTBOX[0].text)
    assert m, mailer.OUTBOX[0].text
    return m.group(1)


def _anon(client):
    client.cookies.clear()
    client.headers.pop("X-CSRF-Token", None)


def test_options(client):
    r = client.get(f"{A}/options").json()
    assert r == {"password_reset_email": True, "password_min_length": 10, "google_login": False}


def test_reset_flow_via_email(client, db):
    register(client)
    old_cookie = client.cookies.get("usk_session")
    _anon(client)

    r = client.post(f"{A}/password-reset", json={"email": "MHS@example.ac.id"})
    assert r.status_code == 202, r.text
    token = _token_from_mail()
    assert mailer.OUTBOX[0].to == "mhs@example.ac.id"
    assert "30 menit" in mailer.OUTBOX[0].text
    # hanya hash yang tersimpan
    assert db.scalar(select(PasswordResetToken.id)) != token

    # password lemah ditolak dan token belum terpakai
    r = client.post(f"{A}/password-reset/confirm", json={"token": token, "new_password": "pendek"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "weak_password"
    r = client.post(f"{A}/password-reset/confirm", json={"token": token, "new_password": NEW_PASSWORD})
    assert r.status_code == 204, r.text

    # sesi lama dicabut; password lama tidak berlaku; token sekali pakai
    client.cookies.set("usk_session", old_cookie)
    assert client.get(f"{A}/me").status_code == 401
    _anon(client)
    assert client.post(f"{A}/login", json={"email": "mhs@example.ac.id", "password": PASSWORD}).status_code == 401
    assert client.post(f"{A}/login", json={"email": "mhs@example.ac.id", "password": NEW_PASSWORD}).status_code == 200
    r = client.post(f"{A}/password-reset/confirm", json={"token": token, "new_password": "lain-lagi-panjang-1"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "reset_token_invalid"


def test_unknown_email_gets_same_answer_without_mail(client):
    register(client)
    _anon(client)
    known = client.post(f"{A}/password-reset", json={"email": "mhs@example.ac.id"})
    mailer.OUTBOX.clear()
    unknown = client.post(f"{A}/password-reset", json={"email": "tidak-ada@example.ac.id"})
    assert unknown.status_code == known.status_code == 202
    assert unknown.json() == known.json()
    assert mailer.OUTBOX == []


def test_new_request_invalidates_previous_token_and_expiry(client, db):
    register(client)
    _anon(client)
    client.post(f"{A}/password-reset", json={"email": "mhs@example.ac.id"})
    first = _token_from_mail()
    mailer.OUTBOX.clear()
    client.post(f"{A}/password-reset", json={"email": "mhs@example.ac.id"})
    second = _token_from_mail()
    r = client.post(f"{A}/password-reset/confirm", json={"token": first, "new_password": NEW_PASSWORD})
    assert r.status_code == 400

    # kedaluwarsa
    for t in db.scalars(select(PasswordResetToken).where(PasswordResetToken.used_at.is_(None))):
        t.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.commit()
    r = client.post(f"{A}/password-reset/confirm", json={"token": second, "new_password": NEW_PASSWORD})
    assert r.status_code == 400 and r.json()["error"]["code"] == "reset_token_invalid"


def test_reset_requests_rate_limited(client):
    register(client)
    _anon(client)
    for _ in range(3):
        assert client.post(f"{A}/password-reset", json={"email": "mhs@example.ac.id"}).status_code == 202
    r = client.post(f"{A}/password-reset", json={"email": "mhs@example.ac.id"})
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_reset_disabled_without_mail(client):
    from app.core.config import get_settings
    from tests.conftest import settings_for_test

    s = settings_for_test()
    s.mail_backend = "disabled"
    client.app.dependency_overrides[get_settings] = lambda: s
    assert client.get(f"{A}/options").json()["password_reset_email"] is False
    r = client.post(f"{A}/password-reset", json={"email": "mhs@example.ac.id"})
    assert r.status_code == 404 and r.json()["error"]["code"] == "password_reset_unavailable"


def test_change_password_must_differ(client):
    register(client)
    r = client.post(f"{A}/change-password", headers=csrf_headers(client),
                    json={"current_password": PASSWORD, "new_password": PASSWORD})
    assert r.status_code == 400 and r.json()["error"]["code"] == "password_reused"


def test_admin_reset_forces_password_change(admin_client, db):
    c = admin_client
    # Pengguna mendaftar di klien lain agar sesinya dapat diperiksa setelah reset.
    from fastapi.testclient import TestClient

    from tests.conftest import ORIGIN

    with TestClient(c.app, headers={"Origin": ORIGIN}) as student:
        me = register(student)
        uid = me["user"]["id"]

        r = c.post(f"/api/v1/admin/users/{uid}/reset-password")
        assert r.status_code == 200, r.text
        temp = r.json()["temporary_password"]
        assert re.fullmatch(r"[a-z2-9]{4}(-[a-z2-9]{4}){3}", temp)

        assert student.get(f"{A}/me").status_code == 401  # sesi lama dicabut
        assert student.post(f"{A}/login", json={"email": "mhs@example.ac.id", "password": temp}).status_code == 200
        assert student.get(f"{A}/me").json()["user"]["must_change_password"] is True
        r = student.get("/api/v1/documents")
        assert r.status_code == 403 and r.json()["error"]["code"] == "password_change_required"
        r = student.post(f"{A}/change-password", headers=csrf_headers(student),
                         json={"current_password": temp, "new_password": NEW_PASSWORD})
        assert r.status_code == 204, r.text
        assert student.get(f"{A}/me").json()["user"]["must_change_password"] is False
        assert student.get("/api/v1/documents").status_code == 200

        # mahasiswa tidak dapat mereset orang lain
        r = student.post(f"/api/v1/admin/users/{uid}/reset-password", headers=csrf_headers(student))
        assert r.status_code == 403

    admin_id = c.get(f"{A}/me").json()["user"]["id"]
    r = c.post(f"/api/v1/admin/users/{admin_id}/reset-password")
    assert r.status_code == 400 and r.json()["error"]["code"] == "self_reset"
    actions = [a["action"] for a in c.get("/api/v1/admin/audit-logs?limit=100").json()]
    assert "auth.password_reset_by_admin" in actions


def test_production_config_checks():
    bad = Settings(environment="production", cookie_secure=False, _env_file=None)
    problems = bad.production_problems()
    assert any("COOKIE_SECURE" in p for p in problems)
    assert any("localhost" in p for p in problems)
    assert any("MAIL_BACKEND=console" in p for p in problems)
    good = Settings(
        _env_file=None, environment="production", cookie_secure=True, allowed_origins=["https://writer.example.id"],
        public_base_url="https://writer.example.id", database_url="postgresql+psycopg://app:s3cret@db/app",
        storage_backend="s3", s3_access_key="k", s3_secret_key="s", mail_backend="smtp", smtp_host="smtp.example.id",
        render_mode="celery", document_encryption_keys=["a" * 44], ledger_signing_key="b" * 44)
    assert good.production_problems() == []
    assert any("DOCUMENT_ENCRYPTION_KEYS" in p for p in problems) and any("LEDGER_SIGNING_KEY" in p for p in problems)


def test_file_mail_backend_writes_eml(tmp_path):
    from email import message_from_bytes, policy

    s = Settings(_env_file=None, mail_backend="file", mail_file_dir=str(tmp_path / "mail"))
    mailer.send(s, mailer.Mail(to="a@example.ac.id", subject="Uji", text="Halo\nhttps://x/reset-password#token=abc"))
    files = list((tmp_path / "mail").glob("*.eml"))
    assert len(files) == 1
    msg = message_from_bytes(files[0].read_bytes(), policy=policy.default)
    assert msg["To"] == "a@example.ac.id" and "token=abc" in msg.get_content()
