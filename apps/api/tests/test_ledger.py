"""Keamanan dokumen: enkripsi saat tersimpan, buku besar berantai bertanda tangan, cap waktu OpenTimestamps."""

import hashlib

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from app.core import crypto
from app.modules.ledger import service as ledger
from app.modules.ledger.migrate import security_migrate
from app.modules.ledger.models import LedgerAnchor, LedgerBlock
from tests.conftest import settings_for_test
from tests.test_documents import D, create, w  # noqa: F401  (fixture w)


def test_envelope_roundtrip_and_tamper_detection():
    value = {"judul": "Kualitas air sumur", "angka": [1, 2, 3]}
    env = crypto.encrypt_json(value)
    assert env["$enc"] == 1 and "Kualitas" not in env["ct"]
    assert crypto.decrypt_json(env) == value
    assert crypto.decrypt_json({"polos": True}) == {"polos": True}  # data lama tetap terbaca
    broken = {**env, "ct": crypto.b64e(b"x" + crypto.b64d(env["ct"])[1:])}
    with pytest.raises(crypto.DecryptionError):
        crypto.decrypt_json(broken)


def test_signature_verifies_and_rejects_other_message():
    sig = crypto.sign(b"abc")
    assert crypto.verify_signature(b"abc", sig)
    assert not crypto.verify_signature(b"abd", sig)


def test_document_content_is_encrypted_in_database(client, w, db):  # noqa: F811
    d = create(client, w, title="Rahasia Penelitian Unik")
    raw = db.execute(text("SELECT content_json FROM documents WHERE id = :id"), {"id": d["id"]}).scalar_one()
    assert raw["$enc"] == 1 and "Rahasia Penelitian Unik" not in str(raw)
    # API tetap mengembalikan isi polos untuk pemiliknya
    assert client.get(f"{D}/{d['id']}").json()["content"]["metadata"]["title"] == "Rahasia Penelitian Unik"


def test_revision_creates_signed_block_and_integrity_report(client, w, db):  # noqa: F811
    d = create(client, w)
    rev = client.post(f"{D}/{d['id']}/revisions").json()
    raw = db.execute(text("SELECT content_json FROM document_revisions WHERE id = :id"), {"id": rev["id"]}).scalar_one()
    assert raw["$enc"] == 1
    b = db.scalar(select(LedgerBlock).where(LedgerBlock.subject_id == rev["id"]))
    assert b is not None and b.kind == "revision" and b.document_id is not None
    assert crypto.verify_signature(b.block_hash.encode(), b.signature)
    assert db.get(LedgerBlock, 0).kind == "genesis"
    assert ledger.verify_chain(db).ok

    r = client.get(f"{D}/{d['id']}/integrity").json()
    assert r["encrypted"] and r["chain"]["ok"] and r["all_verified"]
    assert r["revisions"][0]["block_seq"] == b.seq and r["anchor_pending"] is True


def test_ledger_blocks_are_append_only(client, w, db):  # noqa: F811
    d = create(client, w)
    client.post(f"{D}/{d['id']}/revisions")
    with pytest.raises(DBAPIError):
        with db.begin_nested():
            db.execute(text("UPDATE ledger_blocks SET payload_sha256 = repeat('0', 64)"))


def test_verify_chain_detects_tampering(client, w, db):  # noqa: F811
    d = create(client, w)
    client.post(f"{D}/{d['id']}/revisions")
    db.execute(text("ALTER TABLE ledger_blocks DISABLE TRIGGER ledger_blocks_no_change"))
    db.execute(text("UPDATE ledger_blocks SET payload_sha256 = repeat('a', 64) WHERE kind = 'revision'"))
    db.execute(text("ALTER TABLE ledger_blocks ENABLE TRIGGER ledger_blocks_no_change"))
    db.expire_all()
    r = ledger.verify_chain(db)
    assert not r.ok and "diubah" in (r.problem or "")


def test_anchor_builds_standard_ots_file(client, w, db, monkeypatch):  # noqa: F811
    d = create(client, w)
    client.post(f"{D}/{d['id']}/revisions")
    sent = {}

    def fake_submit(cal, digest, timeout=15.0):
        sent["digest"] = digest
        return b"\xf0\x10" + b"\x00" * 16 + b"\x08\x00\x83\xdf\xe3\x0d\x2e\xf9\x0c\x8e\x00"

    monkeypatch.setattr(ledger, "_submit", fake_submit)
    s = settings_for_test()
    a = ledger.anchor_head(db, s, force=True)
    top = ledger.head(db)
    assert a is not None and a.block_seq == top.seq and sent["digest"] == bytes.fromhex(top.block_hash)
    ots = ledger.ots_file(a)
    assert ots.startswith(ledger.OTS_MAGIC + b"\x01\x08" + bytes.fromhex(top.block_hash))
    # berkas JSON blok yang diunduh memang ber-hash sama dengan blok (pasangan berkas .ots)
    body = client.get(f"/api/v1/ledger/blocks/{top.seq}.json").content
    assert hashlib.sha256(body).hexdigest() == top.block_hash
    assert client.get(f"/api/v1/ledger/anchors/{a.id}.ots").content == ots
    # tanpa blok baru: tidak dicap ulang
    assert ledger.anchor_head(db, s, force=True) is None
    assert client.get(f"{D}/{d['id']}/integrity").json()["anchor"]["block_seq"] == top.seq


def test_anchor_failure_is_recorded_once(client, w, db, monkeypatch):  # noqa: F811
    d = create(client, w)
    client.post(f"{D}/{d['id']}/revisions")

    def offline(*a, **k):
        raise OSError("offline")

    monkeypatch.setattr(ledger, "_submit", offline)
    assert ledger.anchor_head(db, settings_for_test(), force=True) is None
    assert ledger.anchor_head(db, settings_for_test(), force=True) is None
    assert db.scalar(select(LedgerAnchor).where(LedgerAnchor.status == "failed")) is not None
    assert len(db.scalars(select(LedgerAnchor)).all()) == 1


def test_verify_pdf_unknown_and_not_pdf(client):
    r = client.post("/api/v1/verify/pdf", files={"file": ("a.pdf", b"%PDF-1.7 bukan dari naskara", "application/pdf")})
    assert r.status_code == 200 and r.json()["found"] is False
    assert client.post("/api/v1/verify/pdf", files={"file": ("a.txt", b"halo", "text/plain")}).status_code == 422


def test_security_migrate_encrypts_legacy_rows_and_backfills(client, w, db):  # noqa: F811
    d = create(client, w)
    rev = client.post(f"{D}/{d['id']}/revisions").json()
    plain = client.get(f"{D}/{d['id']}").json()["content"]
    # simulasikan data lama: tersimpan polos, belum tercatat di buku besar
    import json
    db.execute(text("UPDATE documents SET content_json = CAST(:v AS jsonb) WHERE id = :id"),
               {"v": json.dumps(plain), "id": d["id"]})
    db.execute(text("ALTER TABLE document_revisions DISABLE TRIGGER document_revisions_append_only"))
    db.execute(text("UPDATE document_revisions SET content_json = CAST(:v AS jsonb) WHERE id = :id"),
               {"v": json.dumps(plain), "id": rev["id"]})
    db.execute(text("ALTER TABLE document_revisions ENABLE TRIGGER document_revisions_append_only"))

    out = security_migrate(db)
    assert out["documents_encrypted"] >= 1 and out["revisions_encrypted"] >= 1 and not out["revisions_skipped"]
    raw = db.execute(text("SELECT content_json FROM documents WHERE id = :id"), {"id": d["id"]}).scalar_one()
    assert raw["$enc"] == 1
    again = security_migrate(db)
    assert again["documents_encrypted"] == 0 and again["revisions_encrypted"] == 0 and again["ledger_blocks_added"] == 0
    assert ledger.verify_chain(db).ok


def test_public_status_and_key(client):
    k = client.get("/api/v1/ledger/public-key").json()
    assert k["algorithm"] == "Ed25519" and len(crypto.b64d(k["public_key"])) == 32
    assert "blocks" in client.get("/api/v1/ledger/status").json()


def test_integrity_detects_tampered_old_block_even_with_cached_chain(client, w, db):  # noqa: F811
    d = create(client, w)
    client.post(f"{D}/{d['id']}/revisions")
    assert client.get(f"{D}/{d['id']}/integrity").json()["all_verified"]  # rantai kini ter-cache
    rev_block = db.scalar(select(LedgerBlock).where(LedgerBlock.kind == "revision"))
    db.execute(text("ALTER TABLE ledger_blocks DISABLE TRIGGER ledger_blocks_no_change"))
    db.execute(text("UPDATE ledger_blocks SET meta = '{\"x\": 1}'::jsonb WHERE seq = :s"), {"s": rev_block.seq})
    db.execute(text("ALTER TABLE ledger_blocks ENABLE TRIGGER ledger_blocks_no_change"))
    db.expire_all()
    assert client.get(f"{D}/{d['id']}/integrity").json()["all_verified"] is False
