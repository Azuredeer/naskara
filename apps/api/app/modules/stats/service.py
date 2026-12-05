"""Statistik pilot untuk super admin: penggunaan, kesehatan render, dan umpan balik.

Hanya angka agregat; tidak ada isi dokumen atau data pribadi.
"""

from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import Date, case, cast, func, select
from sqlalchemy.orm import Session

from app.core.enums import FeedbackStatus, JobStatus
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User
from app.modules.documents.models import Document
from app.modules.feedback.models import Feedback
from app.modules.rendering.models import RenderJob

TZ = "Asia/Jakarta"  # zona harian untuk grafik (WIB); tanpa DST, jadi sama dengan UTC+7
WIB = timezone(timedelta(hours=7))


def _day(col):  # type: ignore[no-untyped-def]
    return cast(func.timezone(TZ, col), Date)


def pilot_stats(db: Session, days: int) -> dict[str, Any]:
    now = datetime.now(UTC)
    since = now - timedelta(days=days)

    users_total, users_new, users_active = db.execute(select(
        func.count(),
        func.count().filter(User.created_at >= since),
        func.count().filter(User.last_login_at >= since),
    ).select_from(User)).one()

    live = Document.deleted_at.is_(None)
    docs_total, docs_new, docs_active = db.execute(select(
        func.count(),
        func.count().filter(Document.created_at >= since),
        func.count().filter(Document.last_saved_at >= since),
    ).select_from(Document).where(live)).one()

    in_period = RenderJob.requested_at >= since
    duration = func.extract("epoch", RenderJob.finished_at - RenderJob.started_at)
    r = db.execute(select(
        func.count(),
        func.count().filter(RenderJob.status == JobStatus.succeeded),
        func.count().filter(RenderJob.status == JobStatus.failed),
        func.count().filter(RenderJob.status.in_([JobStatus.queued, JobStatus.running])),
        func.avg(duration).filter(RenderJob.status == JobStatus.succeeded),
        func.percentile_cont(0.95).within_group(duration).filter(RenderJob.status == JobStatus.succeeded),
    ).where(in_period)).one()
    cache_hits = db.scalar(select(func.count()).select_from(AuditLog)
                           .where(AuditLog.action == "render.cache_hit", AuditLog.created_at >= since)) or 0
    by_error = [{"code": code or "UNKNOWN", "count": n} for code, n in db.execute(
        select(RenderJob.error_code, func.count()).where(in_period, RenderJob.status == JobStatus.failed)
        .group_by(RenderJob.error_code).order_by(func.count().desc()))]

    fb_open, fb_new = db.execute(select(
        func.count().filter(Feedback.status.in_([FeedbackStatus.new, FeedbackStatus.in_progress])),
        func.count().filter(Feedback.created_at >= since),
    ).select_from(Feedback)).one()
    fb_by_cat = {c.value: n for c, n in db.execute(
        select(Feedback.category, func.count()).where(Feedback.created_at >= since).group_by(Feedback.category))}

    # Seri harian (diisi nol untuk hari tanpa kejadian).
    start = (now.astimezone(WIB) - timedelta(days=days - 1)).date()
    series: dict[date, dict[str, Any]] = {
        start + timedelta(days=i): {"renders": 0, "failed": 0, "new_users": 0, "active_documents": 0}
        for i in range(days)}
    rday, uday, dday = _day(RenderJob.requested_at), _day(User.created_at), _day(Document.last_saved_at)
    for d, total, failed in db.execute(
            select(rday, func.count(), func.sum(case((RenderJob.status == JobStatus.failed, 1), else_=0)))
            .where(in_period).group_by(rday)):
        if d in series:
            series[d].update(renders=total, failed=int(failed or 0))
    for d, n in db.execute(select(uday, func.count()).where(User.created_at >= since).group_by(uday)):
        if d in series:
            series[d]["new_users"] = n
    for d, n in db.execute(select(dday, func.count())
                           .where(live, Document.last_saved_at >= since).group_by(dday)):
        if d in series:
            series[d]["active_documents"] = n

    total = r[0]
    return {
        "period_days": days,
        "generated_at": now,
        "users": {"total": users_total, "new": users_new, "active": users_active},
        "documents": {"total": docs_total, "new": docs_new, "active": docs_active},
        "renders": {
            "total": total, "succeeded": r[1], "failed": r[2], "pending": r[3],
            "failure_rate": round(r[2] / total, 4) if total else None,
            "avg_duration_s": round(float(r[4]), 1) if r[4] is not None else None,
            "p95_duration_s": round(float(r[5]), 1) if r[5] is not None else None,
            "cache_hits": cache_hits, "by_error_code": by_error,
        },
        "feedback": {"open": fb_open, "new": fb_new, "by_category": fb_by_cat},
        "daily": [{"date": d.isoformat(), **v} for d, v in sorted(series.items())],
    }
