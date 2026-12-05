"""Pembersihan berkala: PDF pratinjau kedaluwarsa, log render yatim, sesi & token lama.

Dijalankan oleh Celery beat (setiap jam, lihat app/worker.py) atau manual:

    python -m app.cli cleanup

Urutan per item: hapus baris DB dulu (commit per batch), baru objek storage. Bila penghapusan storage gagal,
yang tersisa hanya objek yatim (tidak terjangkau pengguna), bukan baris yang menunjuk file yang hilang.
"""

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import FilePurpose
from app.core.storage import Storage
from app.modules.auth.models import PasswordResetToken, UserSession
from app.modules.files.models import StoredFile
from app.modules.rendering.models import RenderOutput

log = logging.getLogger("usk.cleanup")
BATCH = 200


@dataclass
class CleanupReport:
    previews_deleted: int = 0
    orphan_logs_deleted: int = 0
    sessions_deleted: int = 0
    reset_tokens_deleted: int = 0
    storage_errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {"previews_deleted": self.previews_deleted, "orphan_logs_deleted": self.orphan_logs_deleted,
                "sessions_deleted": self.sessions_deleted, "reset_tokens_deleted": self.reset_tokens_deleted,
                "storage_errors": len(self.storage_errors)}


def _delete_objects(storage: Storage, keys: list[str], report: CleanupReport) -> None:
    for key in keys:
        try:
            storage.delete(key)
        except Exception as e:  # noqa: BLE001 - lanjutkan; objek yatim aman dan dapat dibersihkan manual
            report.storage_errors.append(key)
            log.warning("gagal menghapus objek %s: %s", key, e)


def purge_expired_previews(db: Session, storage: Storage, report: CleanupReport, now: datetime) -> None:
    """Output pratinjau yang lewat expires_at: baris render_outputs + file PDF/log-nya. Job tetap ada (riwayat),
    dan tampil sebagai 'PDF tidak tersedia'. Ekspor (expires_at NULL) tidak pernah dihapus."""
    while True:
        outputs = list(db.scalars(select(RenderOutput).where(RenderOutput.expires_at.is_not(None),
                                                             RenderOutput.expires_at < now).limit(BATCH)))
        if not outputs:
            return
        file_ids = [i for o in outputs for i in (o.pdf_file_id, o.log_file_id) if i]
        files = list(db.scalars(select(StoredFile).where(StoredFile.id.in_(file_ids))))
        keys = [f.storage_key for f in files]
        for o in outputs:
            db.delete(o)
        db.flush()
        for f in files:
            db.delete(f)
        db.commit()
        _delete_objects(storage, keys, report)
        report.previews_deleted += len(outputs)


def purge_orphan_render_logs(db: Session, storage: Storage, report: CleanupReport, now: datetime,
                             retention: timedelta) -> None:
    """Log compile dari render GAGAL (tidak terhubung ke render_outputs) setelah masa simpan berakhir."""
    referenced = select(RenderOutput.log_file_id).where(RenderOutput.log_file_id.is_not(None))
    while True:
        files = list(db.scalars(select(StoredFile).where(
            StoredFile.purpose == FilePurpose.render_log, StoredFile.created_at < now - retention,
            StoredFile.id.not_in(referenced)).limit(BATCH)))
        if not files:
            return
        keys = [f.storage_key for f in files]
        for f in files:
            db.delete(f)
        db.commit()
        _delete_objects(storage, keys, report)
        report.orphan_logs_deleted += len(files)


def purge_sessions_and_tokens(db: Session, report: CleanupReport, now: datetime, retention: timedelta) -> None:
    cutoff = now - retention
    r = db.execute(delete(UserSession).where(or_(UserSession.expires_at < cutoff, UserSession.revoked_at < cutoff)))
    report.sessions_deleted = r.rowcount or 0
    day_ago = now - timedelta(days=1)
    r = db.execute(delete(PasswordResetToken).where(
        or_(PasswordResetToken.expires_at < day_ago, PasswordResetToken.used_at < day_ago)))
    report.reset_tokens_deleted = r.rowcount or 0
    db.commit()


def run_cleanup(db: Session, storage: Storage, settings: Settings, now: datetime | None = None) -> CleanupReport:
    now = now or datetime.now(UTC)
    report = CleanupReport()
    purge_expired_previews(db, storage, report, now)
    purge_orphan_render_logs(db, storage, report, now, timedelta(days=settings.session_retention_days))
    purge_sessions_and_tokens(db, report, now, timedelta(days=settings.session_retention_days))
    log.info("cleanup selesai: %s", report.as_dict())
    return report
