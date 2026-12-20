"""Masuk dengan Google: validasi klaim, state, open redirect, pembuatan & penautan akun (tanpa akses jaringan)."""
import time

import pytest

from app.core.config import get_settings
from app.core.errors import AppError, Forbidden
from app.modules.auth import google
from tests.conftest import csrf_headers, register, settings_for_test

ME = "/api/v1/auth/me"


def google_settings():
    return settings_for_test().model_copy(update={"google_client_id": "cid.apps.googleusercontent.com",
                                                  "google_client_secret": "rahasia"})


def claims(**kw):
    base = {"iss": "https://accounts.google.com", "aud": "cid.apps.googleusercontent.com", "sub": "g-123",
            "email": "Mahasiswa@Gmail.com", "email_verified": True, "name": "Mahasiswa Google",
            "exp": time.time() + 600}
    return base | kw


@pytest.fixture
def gclient(client, monkeypatch):
    client.app.dependency_overrides[get_settings] = google_settings
    calls = {}

    def fake_exchange(settings, code):
        calls["code"] = code
        return google.verify_claims(settings, calls.get("claims") or claims())

    monkeypatch.setattr(google, "exchange_code", fake_exchange)
    client.calls = calls
    return client


def start(client, next_path="/documents/abc"):
    r = client.get("/api/v1/auth/google/start", params={"next": next_path}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith(google.AUTHORIZE_URL)
    state = dict(p.split("=", 1) for p in r.headers["location"].split("?", 1)[1].split("&"))["state"]
    return state


def test_verify_claims_rejects_bad_tokens():
    s = google_settings()
    assert google.verify_claims(s, claims()).email == "mahasiswa@gmail.com"
    with pytest.raises(AppError):
        google.verify_claims(s, claims(aud="aplikasi-lain"))
    with pytest.raises(AppError):
        google.verify_claims(s, claims(iss="https://evil.example"))
    with pytest.raises(AppError):
        google.verify_claims(s, claims(exp=time.time() - 3600))
    with pytest.raises(Forbidden):
        google.verify_claims(s, claims(email_verified=False))


@pytest.mark.parametrize("value,expected", [
    ("/documents/1", "/documents/1"), ("//evil.com", "/dashboard"), ("https://evil.com", "/dashboard"),
    ("/\\evil.com", "/dashboard"), (None, "/dashboard"),
])
def test_safe_next(value, expected):
    assert google.safe_next(value) == expected


def test_disabled_without_credentials(client):
    assert client.get("/api/v1/auth/options").json()["google_login"] is False
    r = client.get("/api/v1/auth/google/start", follow_redirects=False)
    assert r.status_code == 303 and "google_unavailable" in r.headers["location"]


def test_new_user_created_and_signed_in(gclient):
    assert gclient.get("/api/v1/auth/options").json()["google_login"] is True
    state = start(gclient)
    r = gclient.get("/api/v1/auth/google/callback", params={"code": "c1", "state": state}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/documents/abc"
    me = gclient.get(ME).json()
    assert me["user"]["email"] == "mahasiswa@gmail.com" and me["user"]["display_name"] == "Mahasiswa Google"
    assert any(role["role"] == "student" for role in me["roles"])
    # Masuk lagi dengan akun Google yang sama memakai akun yang sama.
    gclient.cookies.clear()
    state = start(gclient)
    gclient.get("/api/v1/auth/google/callback", params={"code": "c2", "state": state}, follow_redirects=False)
    assert gclient.get(ME).json()["user"]["id"] == me["user"]["id"]


def test_existing_password_account_is_linked(gclient):
    user = register(gclient, email="mahasiswa@gmail.com")
    gclient.cookies.clear()
    state = start(gclient)
    gclient.get("/api/v1/auth/google/callback", params={"code": "c", "state": state}, follow_redirects=False)
    assert gclient.get(ME).json()["user"]["id"] == user["user"]["id"]


def test_state_mismatch_rejected(gclient):
    start(gclient)
    r = gclient.get("/api/v1/auth/google/callback", params={"code": "c", "state": "palsu"}, follow_redirects=False)
    assert r.status_code == 303 and "google_state" in r.headers["location"]
    assert gclient.get(ME).status_code == 401 and "code" not in gclient.calls


def test_unverified_email_rejected(gclient):
    gclient.calls["claims"] = claims(email_verified=False)
    state = start(gclient)
    r = gclient.get("/api/v1/auth/google/callback", params={"code": "c", "state": state}, follow_redirects=False)
    assert "google_email_unverified" in r.headers["location"] and gclient.get(ME).status_code == 401


def link_start(client):
    r = client.get("/api/v1/auth/google/start", params={"link": "1"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith(google.AUTHORIZE_URL), r.headers["location"]
    return dict(p.split("=", 1) for p in r.headers["location"].split("?", 1)[1].split("&"))["state"]


def test_logged_in_account_links_google_with_different_email(gclient):
    user = register(gclient, email="nama@mhs.usk.ac.id")
    assert gclient.get(ME).json()["user"]["google_linked"] is False
    state = link_start(gclient)
    r = gclient.get("/api/v1/auth/google/callback", params={"code": "c", "state": state}, follow_redirects=False)
    assert r.headers["location"] == "/account?google=linked"
    me = gclient.get(ME).json()["user"]
    assert me["id"] == user["user"]["id"] and me["google_linked"] and me["has_password"]
    # masuk lagi lewat Google (email Google berbeda) membuka akun yang sama
    gclient.cookies.clear()
    state = start(gclient)
    gclient.get("/api/v1/auth/google/callback", params={"code": "c", "state": state}, follow_redirects=False)
    assert gclient.get(ME).json()["user"]["id"] == user["user"]["id"]
    # lepas tautan
    assert gclient.post("/api/v1/auth/google/unlink", headers=csrf_headers(gclient)).status_code == 204
    assert gclient.get(ME).json()["user"]["google_linked"] is False


def test_link_requires_login(gclient):
    r = gclient.get("/api/v1/auth/google/start", params={"link": "1"}, follow_redirects=False)
    assert r.headers["location"].startswith("/login")


def test_link_rejects_google_account_used_elsewhere(gclient):
    state = start(gclient)  # akun Google g-123 membuat akun baru
    gclient.get("/api/v1/auth/google/callback", params={"code": "c", "state": state}, follow_redirects=False)
    gclient.cookies.clear()
    register(gclient, email="lain@mhs.usk.ac.id")
    state = link_start(gclient)
    r = gclient.get("/api/v1/auth/google/callback", params={"code": "c", "state": state}, follow_redirects=False)
    assert r.headers["location"] == "/account?google=google_in_use"


# --- Admin → Pengaturan: kredensial Google diisi dari aplikasi (tanpa .env / restart) -------------------------
SETTINGS = "/api/v1/admin/settings/google"
CID = "123456789012-abcdefghijklmnop.apps.googleusercontent.com"


def test_admin_enables_google_from_app(admin_client):
    assert admin_client.get("/api/v1/auth/options").json()["google_login"] is False
    s = admin_client.get(SETTINGS).json()
    assert s["enabled"] is False and s["source"] is None
    assert s["redirect_uri"].endswith("/api/v1/auth/google/callback")

    r = admin_client.put(SETTINGS, json={"client_id": CID, "client_secret": "GOCSPX-rahasia-uji-1234"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["enabled"] and body["source"] == "admin" and body["client_id"] == CID
    assert body["secret_hint"] == "••••1234" and "rahasia" not in r.text  # secret tidak pernah dikirim balik
    assert admin_client.get("/api/v1/auth/options").json()["google_login"] is True
    loc = admin_client.get("/api/v1/auth/google/start", follow_redirects=False).headers["location"]
    assert loc.startswith(google.AUTHORIZE_URL) and f"client_id={CID}" in loc

    # Ganti Client ID tanpa mengetik ulang secret: secret lama dipakai
    cid2 = CID.replace("123456789012", "999999999999")
    assert admin_client.put(SETTINGS, json={"client_id": cid2}).json()["secret_hint"] == "••••1234"

    assert admin_client.delete(SETTINGS).status_code == 204
    assert admin_client.get("/api/v1/auth/options").json()["google_login"] is False


def test_google_settings_validation_and_access(admin_client, client, db):
    assert admin_client.put(SETTINGS, json={"client_id": "bukan-client-id-google-yang-benar",
                                            "client_secret": "GOCSPX-rahasia-uji-1234"}).status_code == 422
    assert admin_client.put(SETTINGS, json={"client_id": CID}).status_code == 422  # belum ada secret tersimpan


def test_google_settings_super_admin_only(client):
    register(client)
    client.headers.update(csrf_headers(client))
    assert client.get(SETTINGS).status_code == 403
    assert client.put(SETTINGS, json={"client_id": CID, "client_secret": "GOCSPX-rahasia-uji-1234"}).status_code == 403


def test_secret_encrypted_at_rest(admin_client, db):
    from sqlalchemy import text

    admin_client.put(SETTINGS, json={"client_id": CID, "client_secret": "GOCSPX-rahasia-uji-1234"})
    raw = db.execute(text("SELECT value::text FROM app_settings WHERE key = 'google_login'")).scalar_one()
    assert "rahasia" not in raw and '"$enc"' in raw
