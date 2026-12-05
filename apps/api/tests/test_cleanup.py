"""M8a: pembersihan berkala (PDF pratinjau kedaluwarsa, log render yatim, sesi & token lama)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.enums import FilePurpose, JobStatus, RenderKind
from app.modules.auth.models import PasswordResetToken, User, UserSession
from app.modules.documents.models import Document, DocumentRevision
from app.modules.files.models import StoredFile
from app.modules.ops.cleanup import run_cleanup
from app.modules.rendering.models import RenderJob, RenderOutput
from tests.conftest import settings_for_test
from tests.m3 import login
from tests.test_rendering import w  # noqa: F401  (fixture: template terbit + storage lokal)

NOW = datetime.now(UTC)


def _file(db, storage, key: str, purpose: FilePurpose, created_at: datetime | None = None) -> StoredFile:
    storage.put(key, b"%PDF-1.7 isi", "application/pdf")
    f = StoredFile(bucket="test-bucket", storage_key=key, purpose=purpose, mime_type="application/pdf", size_bytes=12,
                   sha256="0" * 64)
    if created_at:
        f.created_at = created_at
    db.add(f)
    db.flush()
    return f


def _output(db, storage, doc: Document, expires_at: datetime | None) -> RenderOutput:
    rev = db.scalar(select(DocumentRevision).where(DocumentRevision.document_id == doc.id))
    job = RenderJob(document_id=doc.id, revision_id=rev.id, template_version_id=doc.template_version_id,
                    kind=RenderKind.preview if expires_at else RenderKind.export, status=JobStatus.succeeded,
                    cache_key=uuid.uuid4().hex * 2, engine="lualatex", attempt=1)
    db.add(job)
    db.flush()
    pdf = _file(db, storage, f"renders/{job.id}/document.pdf", FilePurpose.render_pdf)
    log = _file(db, storage, f"renders/{job.id}/compile.log", FilePurpose.render_log)
    out = RenderOutput(render_job_id=job.id, pdf_file_id=pdf.id, log_file_id=log.id, cache_key=job.cache_key,
                       page_count=1, renderer_version="t", engine="lualatex", expires_at=expires_at)
    db.add(out)
    db.flush()
    return out


def test_cleanup_purges_only_what_is_expired(client, w, db):  # noqa: F811
    login(client, w.student)
    d = client.post("/api/v1/documents", json={"template_version_id": str(w.version.id)}).json()
    doc = db.get(Document, uuid.UUID(d["id"]))
    storage = w.storage

    expired = _output(db, storage, doc, NOW - timedelta(hours=1))
    fresh = _output(db, storage, doc, NOW + timedelta(hours=5))
    export = _output(db, storage, doc, None)
    expired_keys = [db.get(StoredFile, i).storage_key for i in (expired.pdf_file_id, expired.log_file_id)]
    expired_job = expired.render_job_id
    old_orphan = _file(db, storage, "renders/x/compile.log", FilePurpose.render_log, NOW - timedelta(days=40))
    new_orphan = _file(db, storage, "renders/y/compile.log", FilePurpose.render_log, NOW - timedelta(days=1))

    user = db.get(User, w.student.id)
    db.add(UserSession(id="a" * 64, user_id=user.id, csrf_token_hash="b" * 64, expires_at=NOW - timedelta(days=31)))
    db.add(UserSession(id="c" * 64, user_id=user.id, csrf_token_hash="d" * 64, expires_at=NOW + timedelta(hours=1)))
    db.add(PasswordResetToken(id="e" * 64, user_id=user.id, expires_at=NOW - timedelta(days=2)))
    db.add(PasswordResetToken(id="f" * 64, user_id=user.id, expires_at=NOW + timedelta(minutes=10)))
    db.commit()

    report = run_cleanup(db, storage, settings_for_test(), now=NOW)
    assert report.previews_deleted == 1 and report.orphan_logs_deleted == 1
    assert report.sessions_deleted == 1 and report.reset_tokens_deleted == 1 and report.storage_errors == []

    remaining = {o.id for o in db.scalars(select(RenderOutput))}
    assert remaining == {fresh.id, export.id}
    assert db.get(RenderJob, expired_job) is not None  # riwayat job tetap ada
    for key in expired_keys:
        with pytest.raises(FileNotFoundError):
            storage.get(key)  # objek storage ikut dihapus
    assert storage.get(db.get(StoredFile, fresh.pdf_file_id).storage_key)
    assert db.get(StoredFile, old_orphan.id) is None and db.get(StoredFile, new_orphan.id) is not None
    assert db.get(UserSession, "c" * 64) is not None and db.get(PasswordResetToken, "f" * 64) is not None

    # Job yang outputnya dibersihkan tampil sebagai PDF tidak tersedia
    j = client.get(f"/api/v1/renders/{expired_job}").json()
    assert j["status"] == "succeeded" and j["pdf_available"] is False

    # Idempoten
    again = run_cleanup(db, storage, settings_for_test(), now=NOW)
    assert again.previews_deleted == again.orphan_logs_deleted == 0
