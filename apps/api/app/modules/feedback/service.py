import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from app.core import ratelimit
from app.core.config import Settings
from app.core.enums import FeedbackStatus
from app.core.errors import NotFound
from app.modules.access import scoping
from app.modules.audit.service import record
from app.modules.auth.models import User
from app.modules.documents.models import Document
from app.modules.feedback.models import Feedback
from app.modules.feedback.schemas import FeedbackIn, FeedbackUpdate
from app.modules.org.models import StudyProgram
from app.modules.rendering.models import RenderJob


def create(db: Session, settings: Settings, user: User, body: FeedbackIn, *, user_agent: str | None,
           ip: str | None) -> Feedback:
    ratelimit.check_feedback(db, actor_id=user.id, per_hour=settings.feedback_max_per_user_per_hour)
    context: dict[str, Any] = {}
    if user_agent:
        context["user_agent"] = user_agent[:300]
    doc_id = None
    if body.document_id:
        # Hanya dokumen milik pengirim yang ditautkan; id asing diabaikan diam-diam (bukan oracle keberadaan).
        doc = db.get(Document, body.document_id)
        if doc and doc.owner_id == user.id and doc.deleted_at is None:
            doc_id = doc.id
            if body.render_job_id:
                job = db.get(RenderJob, body.render_job_id)
                if job and job.document_id == doc.id:
                    context["render_job"] = {"id": str(job.id), "status": job.status.value,
                                             "error_code": job.error_code, "error_node_id": job.error_node_id}
    fb = Feedback(user_id=user.id, document_id=doc_id, category=body.category, message=body.message.strip(),
                  page_path=(body.page_path or "").strip() or None, context=context)
    db.add(fb)
    db.flush()
    record(db, action="feedback.created", entity_type="feedback", entity_id=fb.id, actor_id=user.id, ip=ip,
           category=body.category.value)
    return fb


def _query():  # type: ignore[no-untyped-def]
    handler = aliased(User)
    return (select(Feedback, User.email, User.display_name, Document.title, handler.display_name, StudyProgram.name)
            .outerjoin(User, User.id == Feedback.user_id)
            .outerjoin(StudyProgram, StudyProgram.id == User.study_program_id)
            .outerjoin(Document, Document.id == Feedback.document_id)
            .outerjoin(handler, handler.id == Feedback.handled_by))


def _out(fb: Feedback, email: str | None, name: str | None, title: str | None, hname: str | None,
         program: str | None = None) -> dict[str, Any]:
    return {"id": fb.id, "category": fb.category, "status": fb.status, "message": fb.message,
            "page_path": fb.page_path, "context": fb.context or {}, "admin_note": fb.admin_note,
            "created_at": fb.created_at, "updated_at": fb.updated_at, "user_id": fb.user_id, "user_email": email,
            "user_name": name, "user_study_program": program,
            "document_id": fb.document_id, "document_title": title, "handled_by_name": hname}


def list_feedback(db: Session, *, status: FeedbackStatus | None, limit: int, offset: int,
                  programs: frozenset[uuid.UUID] | None = None) -> list[dict[str, Any]]:
    """`programs`: hanya umpan balik dari pengguna di prodi tersebut (None = semua, untuk super admin)."""
    q = _query().order_by(Feedback.created_at.desc(), Feedback.id.desc()).limit(limit).offset(offset)
    if programs is not None:
        q = q.where(User.study_program_id.in_(programs))
    if status:
        q = q.where(Feedback.status == status)
    return [_out(*row) for row in db.execute(q)]


def update(db: Session, feedback_id: uuid.UUID, body: FeedbackUpdate, actor: User, ip: str | None) -> dict[str, Any]:
    fb = db.get(Feedback, feedback_id)
    sender = db.get(User, fb.user_id) if fb and fb.user_id else None
    # Di luar cakupan admin diperlakukan sama dengan tidak ada (bukan oracle keberadaan).
    if fb is None or not scoping.can_see_program(db, actor.id, sender.study_program_id if sender else None):
        raise NotFound("Umpan balik tidak ditemukan.")
    old = fb.status
    fb.status = body.status
    fb.admin_note = (body.admin_note or "").strip() or None
    fb.handled_by = actor.id
    db.flush()
    db.refresh(fb)
    record(db, action="feedback.updated", entity_type="feedback", entity_id=fb.id, actor_id=actor.id, ip=ip,
           old_status=old.value, new_status=body.status.value)
    return _out(*db.execute(_query().where(Feedback.id == fb.id)).one())
