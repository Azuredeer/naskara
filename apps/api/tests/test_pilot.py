"""M7a: pembatasan laju, umpan balik, statistik pilot."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from app.core import ratelimit
from app.core.errors import TooManyRequests
from app.modules.audit.models import AuditLog
from tests.conftest import PASSWORD, csrf_headers, register


def _fail_login(client, email="mhs@example.ac.id"):
    return client.post("/api/v1/auth/login", json={"email": email, "password": "salah-salah-salah"})


# --- pembatasan laju --------------------------------------------------------------------------

def test_login_locked_after_repeated_failures(client):
    register(client)
    client.post("/api/v1/auth/logout", headers=csrf_headers(client))
    for _ in range(5):
        assert _fail_login(client).status_code == 401
    r = client.post("/api/v1/auth/login", json={"email": "MHS@example.ac.id", "password": PASSWORD})
    assert r.status_code == 429, r.text  # password benar pun ditolak selama terkunci
    assert r.json()["error"]["code"] == "rate_limited"
    assert 0 < int(r.headers["Retry-After"]) <= 15 * 60
    assert "menit" in r.json()["error"]["message"]


def test_lock_is_per_email(client):
    register(client)
    register(client, "lain@example.ac.id")
    client.post("/api/v1/auth/logout", headers=csrf_headers(client))
    for _ in range(5):
        _fail_login(client)
    r = client.post("/api/v1/auth/login", json={"email": "lain@example.ac.id", "password": PASSWORD})
    assert r.status_code == 200


def test_old_failures_outside_window_are_ignored(db):
    old = datetime.now(UTC) - timedelta(minutes=16)
    for _ in range(5):
        db.add(AuditLog(action="auth.login_failed", entity_type="user", metadata_={"email": "a@x.id"},
                        created_at=old))
    db.flush()
    ratelimit.check_login(db, email="a@x.id", ip=None, window_minutes=15, per_email=5, per_ip=30)


def test_per_ip_limits(db):
    for i in range(3):
        db.add(AuditLog(action="auth.login_failed", entity_type="user", ip="10.0.0.9",
                        metadata_={"email": f"u{i}@x.id"}))
        db.add(AuditLog(action="user.registered", entity_type="user", ip="10.0.0.9"))
    db.flush()
    with pytest.raises(TooManyRequests):
        ratelimit.check_login(db, email="baru@x.id", ip="10.0.0.9", window_minutes=15, per_email=5, per_ip=3)
    ratelimit.check_login(db, email="baru@x.id", ip="10.0.0.10", window_minutes=15, per_email=5, per_ip=3)
    with pytest.raises(TooManyRequests):
        ratelimit.check_register(db, ip="10.0.0.9", per_hour=3)
    ratelimit.check_register(db, ip=None, per_hour=3)  # IP tak diketahui: tidak dibatasi per IP
    ratelimit.check_register(db, ip="10.0.0.9", per_hour=0)  # 0 = nonaktif


def test_rate_index_exists(db):
    assert db.scalar(text("SELECT 1 FROM pg_indexes WHERE indexname = 'ix_audit_logs_rate'")) == 1


# --- umpan balik ------------------------------------------------------------------------------

def test_feedback_roundtrip(admin_client, client, db):
    # admin_client dan client adalah objek yang sama; pakai login bergantian.
    admin_client.post("/api/v1/auth/logout")
    register(client, "pelapor@example.ac.id")
    h = csrf_headers(client)
    r = client.post("/api/v1/feedback", headers=h, json={
        "category": "bug", "message": "  Tombol PDF tidak muncul  ", "page_path": "/documents/x"})
    assert r.status_code == 201, r.text
    fid = r.json()["id"]

    # mahasiswa tidak dapat membaca daftar umpan balik
    assert client.get("/api/v1/admin/feedback").status_code == 403
    assert client.get("/api/v1/admin/stats").status_code == 403

    client.post("/api/v1/auth/logout", headers=h)
    client.post("/api/v1/auth/login", json={"email": "admin@example.ac.id", "password": PASSWORD})
    h = csrf_headers(client)
    items = client.get("/api/v1/admin/feedback").json()
    assert [i["id"] for i in items] == [fid]
    assert items[0]["message"] == "Tombol PDF tidak muncul"
    assert items[0]["user_email"] == "pelapor@example.ac.id"
    assert items[0]["status"] == "new"
    assert "user_agent" in items[0]["context"]

    r = client.patch(f"/api/v1/admin/feedback/{fid}", headers=h, json={"status": "resolved", "admin_note": "Sudah"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "resolved" and r.json()["handled_by_name"] == "Admin Uji"
    assert client.get("/api/v1/admin/feedback?status=new").json() == []
    assert len(client.get("/api/v1/admin/feedback?status=resolved").json()) == 1
    actions = db.scalars(text("SELECT action FROM audit_logs WHERE entity_type = 'feedback' ORDER BY id")).all()
    assert actions == ["feedback.created", "feedback.updated"]


def test_feedback_validation_and_foreign_document(client, db):
    import uuid

    register(client)
    h = csrf_headers(client)
    assert client.post("/api/v1/feedback", headers=h, json={"category": "bug", "message": ""}).status_code == 422
    assert client.post("/api/v1/feedback", headers=h, json={"category": "lain", "message": "x"}).status_code == 422
    # dokumen yang bukan milik pengirim diabaikan, tidak bocor keberadaannya
    r = client.post("/api/v1/feedback", headers=h,
                    json={"category": "question", "message": "Bagaimana?", "document_id": str(uuid.uuid4())})
    assert r.status_code == 201
    assert db.scalar(text("SELECT document_id FROM feedback")) is None


def test_feedback_rate_limited(client, db):
    me = register(client)
    for _ in range(20):
        db.add(AuditLog(action="feedback.created", entity_type="feedback", actor_id=me["user"]["id"]))
    db.flush()
    r = client.post("/api/v1/feedback", headers=csrf_headers(client), json={"category": "bug", "message": "x"})
    assert r.status_code == 429


# --- statistik --------------------------------------------------------------------------------

def test_stats_shape_and_counts(admin_client, db):
    db.add(AuditLog(action="render.cache_hit", entity_type="document"))
    db.flush()
    r = admin_client.get("/api/v1/admin/stats?days=7")
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["period_days"] == 7
    assert s["users"]["total"] >= 1 and s["users"]["active"] >= 1  # admin baru saja login
    assert s["renders"]["total"] == 0 and s["renders"]["failure_rate"] is None
    assert s["renders"]["cache_hits"] == 1
    assert len(s["daily"]) == 7
    assert s["daily"][-1]["new_users"] >= 1
    assert admin_client.get("/api/v1/admin/stats?days=0").status_code == 422
    assert admin_client.get("/api/v1/admin/stats?days=91").status_code == 422
