"""Pembatasan laju berbasis audit_logs.

Kejadian yang dibatasi (login gagal, pendaftaran) memang sudah dicatat di audit log, jadi hitungannya
diambil dari sana: berlaku lintas instance API, tidak butuh Redis, dan tetap tercatat sebagai jejak audit.
Indeks parsial `ix_audit_logs_rate` (migrasi 0008) membuat kueri ini murah.
"""

import math
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import TooManyRequests
from app.modules.audit.models import AuditLog

RATE_LIMITED_ACTIONS = ("auth.login_failed", "user.registered", "feedback.created", "auth.password_reset_requested",
                        "references.doi_lookup")


def _check(db: Session, *, action: str, window: timedelta, limit: int, message: str, ip: str | None = None,
           email: str | None = None, actor_id: object | None = None) -> None:
    if limit <= 0:
        return
    since = datetime.now(UTC) - window
    q = select(func.count(), func.min(AuditLog.created_at)).where(AuditLog.action == action,
                                                                  AuditLog.created_at > since)
    if ip is not None:
        q = q.where(AuditLog.ip == ip)
    if email is not None:
        q = q.where(AuditLog.metadata_["email"].astext == email)
    if actor_id is not None:
        q = q.where(AuditLog.actor_id == actor_id)
    count, oldest = db.execute(q).one()
    if count >= limit:
        retry = max(1, math.ceil(((oldest + window) - datetime.now(UTC)).total_seconds())) if oldest else 60
        minutes = max(1, math.ceil(retry / 60))
        raise TooManyRequests(message.format(minutes=minutes), details={"retry_after_s": retry})


def check_login(db: Session, *, email: str, ip: str | None, window_minutes: int, per_email: int,
                per_ip: int) -> None:
    window = timedelta(minutes=window_minutes)
    msg = "Terlalu banyak percobaan login gagal. Coba lagi dalam {minutes} menit."
    _check(db, action="auth.login_failed", window=window, limit=per_email, message=msg, email=email)
    if ip:
        _check(db, action="auth.login_failed", window=window, limit=per_ip, message=msg, ip=ip)


def check_register(db: Session, *, ip: str | None, per_hour: int) -> None:
    if ip:
        _check(db, action="user.registered", window=timedelta(hours=1), limit=per_hour, ip=ip,
               message="Terlalu banyak pendaftaran dari jaringan ini. Coba lagi dalam {minutes} menit.")


def check_feedback(db: Session, *, actor_id: object, per_hour: int) -> None:
    _check(db, action="feedback.created", window=timedelta(hours=1), limit=per_hour, actor_id=actor_id,
           message="Terlalu banyak umpan balik terkirim. Coba lagi dalam {minutes} menit.")


def check_password_reset(db: Session, *, email: str, ip: str | None, per_email: int, per_ip: int) -> None:
    msg = "Terlalu banyak permintaan reset password. Coba lagi dalam {minutes} menit."
    _check(db, action="auth.password_reset_requested", window=timedelta(hours=1), limit=per_email, message=msg,
           email=email)
    if ip:
        _check(db, action="auth.password_reset_requested", window=timedelta(hours=1), limit=per_ip, message=msg,
               ip=ip)


def check_doi_lookup(db: Session, *, actor_id: object, per_hour: int) -> None:
    _check(db, action="references.doi_lookup", window=timedelta(hours=1), limit=per_hour, actor_id=actor_id,
           message="Terlalu banyak pencarian DOI. Coba lagi dalam {minutes} menit.")
