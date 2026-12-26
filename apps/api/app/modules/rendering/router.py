import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.deps import Principal, current_principal
from app.core.enums import JobStatus, RenderKind
from app.core.storage import Storage, get_storage
from app.modules.documents import service as docs
from app.modules.rendering import service
from app.modules.rendering.models import RenderJob

router = APIRouter(tags=["rendering"])


class RenderIn(BaseModel):
    kind: Literal["preview", "export", "draft"] = "preview"
    prefetch: bool = False   # persiapan otomatis di latar (dilewati bila dokumen sedang dirender)


class RenderJobOut(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    kind: RenderKind
    status: JobStatus
    revision_no: int | None
    error_code: str | None
    error_message: str | None
    error_node_id: str | None
    requested_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
    page_count: int | None
    expires_at: datetime | None
    pdf_available: bool
    warnings: list[dict] = []
    parts: list[dict] = []   # bagian yang dapat diunduh terpisah: {"id", "label", "pages" (jumlah halaman)}


@router.post("/documents/{document_id}/renders", response_model=RenderJobOut, status_code=status.HTTP_202_ACCEPTED)
def request_render(document_id: uuid.UUID, body: RenderIn, background: BackgroundTasks,
                   p: Principal = Depends(current_principal), db: Session = DbSession,
                   storage: Storage = Depends(get_storage), settings: Settings = Depends(get_settings)):
    doc = docs.get_owned(db, document_id, p.user)
    job, pending = service.request_render(db, doc, p.user, RenderKind(body.kind), prefetch=body.prefetch)
    if pending:
        if settings.render_mode == "inline":
            service.run_render(db, job.id, storage, settings)
        else:
            db.commit()  # worker/tugas latar harus melihat job sebelum dikerjakan
            if settings.render_mode == "background":
                background.add_task(_run_in_new_session, job.id, storage, settings)
            else:
                from app.worker import render_document

                render_document.delay(str(job.id))
    return service.job_out(db, job)


def _run_in_new_session(job_id: uuid.UUID, storage: Storage, settings: Settings) -> None:
    try:
        service.execute_job(job_id, storage, settings)
    except Exception:  # noqa: BLE001 - tugas latar: jangan biarkan job tertinggal "mengantre" selamanya
        import logging

        from app.core.db import get_engine

        logging.getLogger("usk.render").exception("render job %s gagal di tugas latar", job_id)
        with Session(get_engine()) as db, db.begin():
            job = db.get(RenderJob, job_id)
            if job is not None and job.status in (JobStatus.queued, JobStatus.running):
                service._fail(job, "INTERNAL", "Terjadi kesalahan pada server render. Coba lagi nanti.")  # noqa: SLF001


@router.get("/documents/{document_id}/renders", response_model=list[RenderJobOut])
def list_renders(document_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    doc = docs.get_owned(db, document_id, p.user)
    return [service.job_out(db, j) for j in service.list_jobs(db, doc)]


@router.get("/renders/{job_id}", response_model=RenderJobOut)
def get_render(job_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    job, _ = service.get_owned_job(db, job_id, p.user)
    return service.job_out(db, job)


@router.get("/renders/{job_id}/pdf")
def render_pdf(job_id: uuid.UUID, download: bool = False, parts: str | None = None,
               p: Principal = Depends(current_principal), db: Session = DbSession,
               storage: Storage = Depends(get_storage)) -> Response:
    """`parts`: id bagian dipisah koma (lihat RenderJobOut.parts) untuk mengunduh sebagian dokumen saja."""
    job, doc = service.get_owned_job(db, job_id, p.user)
    f = service.pdf_file(db, job)
    filename = "".join(c if c.isalnum() or c in " -_" else "_" for c in doc.title)[:80].strip() or "dokumen"
    data = storage.get(f.storage_key)
    if parts:
        out = service.output_of(db, job)
        wanted = [x for x in parts.split(",") if x][:200]
        data = service.excerpt_pdf(data, (out.parts or []) if out else [], wanted)
        filename = f"{filename[:68]} (sebagian)"
    disposition = "attachment" if download else "inline"
    return Response(data, media_type="application/pdf", headers={
        "Content-Disposition": f'{disposition}; filename="{filename}.pdf"',
        "Cache-Control": "private, max-age=300", "X-Content-Type-Options": "nosniff"})
