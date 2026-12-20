"""`python -m app.cli security-migrate`: enkripsi data lama dan catat riwayat lama ke buku besar.

Aman dijalankan berulang (idempoten):
1. Isi dokumen yang belum terenkripsi, atau terenkripsi dengan kunci lama, dienkripsi dengan kunci aktif.
2. Revisi lama juga dienkripsi. Tabel revisi append-only, jadi trigger-nya dimatikan HANYA di dalam transaksi ini
   dan hanya untuk mengganti bentuk penyimpanan; setiap baris diperiksa: isi yang dienkripsi harus menghasilkan
   SHA-256 yang sama dengan sidik jari revisinya, kalau tidak baris itu dilewati dan dilaporkan.
3. Revisi dan PDF (draf/final) yang belum punya blok dicatat ke buku besar, urut menurut waktu dibuat.
"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core import crypto
from app.modules.audit.service import record
from app.modules.ledger import service as ledger
from app.modules.ledger.models import LedgerBlock


def _sha(content: dict) -> str:
    from app.modules.documents.service import _sha as doc_sha

    return doc_sha(content)


def _reencrypt_table(db: Session, table: str, *, check_sha: bool) -> tuple[int, list[str]]:
    done, skipped = 0, []
    cols = "id, content_json" + (", content_sha256" if check_sha else "")
    for row in db.execute(text(f"SELECT {cols} FROM {table}")).all():  # noqa: S608 - nama tabel konstan
        raw: Any = row[1]
        if not crypto.needs_reencrypt(raw):
            continue
        plain = crypto.decrypt_json(raw)
        if check_sha and _sha(plain) != row[2]:
            skipped.append(str(row[0]))
            continue
        db.execute(text(f"UPDATE {table} SET content_json = CAST(:v AS jsonb) WHERE id = :id"),  # noqa: S608
                   {"v": json.dumps(crypto.encrypt_json(plain)), "id": row[0]})
        done += 1
    return done, skipped


def security_migrate(db: Session) -> dict[str, Any]:
    out: dict[str, Any] = {}
    out["documents_encrypted"], _ = _reencrypt_table(db, "documents", check_sha=False)
    db.execute(text("ALTER TABLE document_revisions DISABLE TRIGGER document_revisions_append_only"))
    try:
        out["revisions_encrypted"], out["revisions_skipped"] = _reencrypt_table(db, "document_revisions",
                                                                                check_sha=True)
    finally:
        db.execute(text("ALTER TABLE document_revisions ENABLE TRIGGER document_revisions_append_only"))

    recorded = set(db.scalars(select(LedgerBlock.subject_id).where(LedgerBlock.subject_id.is_not(None))))
    events: list[tuple[Any, str, Any, Any, str, dict[str, Any]]] = []
    for r in db.execute(text("SELECT id, document_id, content_sha256, revision_no, reason, created_at "
                             "FROM document_revisions")).all():
        if r.id not in recorded:
            events.append((r.created_at, "revision", r.document_id, r.id, r.content_sha256,
                           {"revision_no": r.revision_no, "reason": str(r.reason), "backfilled": True}))
    for r in db.execute(text(
            "SELECT o.id, o.created_at, o.page_count, j.document_id, j.revision_id, j.kind, f.sha256 "
            "FROM render_outputs o JOIN render_jobs j ON j.id = o.render_job_id "
            "JOIN stored_files f ON f.id = o.pdf_file_id WHERE j.kind IN ('export', 'draft')")).all():
        if r.id not in recorded:
            events.append((r.created_at, "render", r.document_id, r.id, r.sha256,
                           {"kind": str(r.kind), "revision_id": str(r.revision_id), "pages": r.page_count,
                            "backfilled": True}))
    events.sort(key=lambda e: e[0])
    for _, kind, doc_id, subject_id, sha, meta in events:
        ledger.append(db, kind, sha, document_id=doc_id, subject_id=subject_id, meta=meta)
    out["ledger_blocks_added"] = len(events)
    if any(out[k] for k in ("documents_encrypted", "revisions_encrypted", "ledger_blocks_added")):
        record(db, action="security.migrated", entity_type="system", **{k: v for k, v in out.items()
                                                                        if k != "revisions_skipped"},
               revisions_skipped=len(out["revisions_skipped"]))
    return out
