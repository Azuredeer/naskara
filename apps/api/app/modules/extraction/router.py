import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.deps import Principal, current_principal
from app.core.enums import ScopeType, SourceKind
from app.core.errors import AppError
from app.core.storage import Storage, get_storage
from app.modules.access import service as access
from app.modules.extraction import service
from app.modules.extraction.models import ExtractionRun

router = APIRouter(prefix="/admin", tags=["extraction"])
MAX_FILE_BYTES = 30 * 1024 * 1024


@router.get("/guideline-imports/options")
def options(settings: Settings = Depends(get_settings), _: Principal = Depends(current_principal)) -> dict[str, Any]:
    return {"enabled": service.enabled(settings), "max_files": service.MAX_FILES,
            "max_pdf_mb": service.MAX_PDF_BYTES_TOTAL // (1024 * 1024), "max_pages": service.MAX_PAGES_TOTAL,
            "document_types": list(service.DOCUMENT_TYPES), "kinds": [k.value for k in SourceKind]}


@router.post("/guideline-imports", status_code=status.HTTP_202_ACCEPTED)
async def create_import(
    background: BackgroundTasks,
    title: str = Form(min_length=3, max_length=300),
    scope_type: ScopeType = Form(),
    scope_id: uuid.UUID | None = Form(default=None),
    document_type: str = Form(),
    variant: str | None = Form(default=None, max_length=60),
    kinds: list[SourceKind] = Form(),
    files: list[UploadFile] = File(),
    p: Principal = Depends(current_principal),
    db: Session = DbSession,
    storage: Storage = Depends(get_storage),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Unggah peraturan resmi (PDF panduan/scan, contoh template PDF, template Word) → ekstraksi otomatis."""
    if len(kinds) != len(files):
        raise AppError("Setiap berkas harus diberi jenis.", code="invalid_files", status_code=422)
    uploads = []
    for f, k in zip(files, kinds, strict=True):
        data = await f.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise AppError(f"{f.filename}: berkas melebihi 30 MB.", code="files_too_large", status_code=422)
        uploads.append(service.Upload(filename=(f.filename or "berkas")[:255], kind=k, data=data))
    g, run = service.create_import(db, storage, settings, actor_id=p.user.id,
                                   scope=access.Scope(scope_type, scope_id), title=title, document_type=document_type,
                                   variant=variant, uploads=uploads)
    _dispatch(db, run, background, storage, settings)
    return service.run_out(run, g)


def _dispatch(db: Session, run: ExtractionRun, background: BackgroundTasks, storage: Storage,
              settings: Settings) -> None:
    if settings.extraction_mode == "inline":
        service.run_extraction(db, run.id, storage, settings)
        return
    db.commit()  # worker/tugas latar harus melihat job sebelum dikerjakan
    if settings.extraction_mode == "background":
        background.add_task(_run_in_new_session, run.id, storage, settings)
    else:
        from app.worker import extract_guideline

        extract_guideline.delay(str(run.id))


def _run_in_new_session(run_id: uuid.UUID, storage: Storage, settings: Settings) -> None:
    from app.core.db import get_engine

    with Session(get_engine()) as db:
        service.run_extraction(db, run_id, storage, settings)


@router.get("/extraction-runs/{run_id}")
def get_run(run_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession) -> dict[str, Any]:
    run, g = service.get_run(db, run_id, p.user.id)
    return service.run_out(run, g)


@router.get("/guidelines/{guideline_id}/extraction-runs")
def list_runs(guideline_id: uuid.UUID, p: Principal = Depends(current_principal),
              db: Session = DbSession) -> list[dict[str, Any]]:
    out = []
    for run in db.scalars(select(ExtractionRun).where(ExtractionRun.guideline_id == guideline_id)
                          .order_by(ExtractionRun.requested_at.desc())):
        r, g = service.get_run(db, run.id, p.user.id)
        out.append(service.run_out(r, g))
    return out


@router.post("/extraction-runs/{run_id}/retry", status_code=status.HTTP_202_ACCEPTED)
def retry(run_id: uuid.UUID, background: BackgroundTasks, p: Principal = Depends(current_principal),
          db: Session = DbSession, storage: Storage = Depends(get_storage),
          settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    run, g = service.get_run(db, run_id, p.user.id)
    access.require_scope_role(db, p.user.id, service.EDITORS, access.Scope(g.scope_type, g.scope_id),
                              "mengulang ekstraksi")
    new = service.retry(db, run, p.user.id)
    _dispatch(db, new, background, storage, settings)
    return service.run_out(new, g)
