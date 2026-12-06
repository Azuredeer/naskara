import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.db import DbSession
from app.core.deps import Principal, current_principal
from app.core.enums import SourceKind
from app.core.errors import AppError
from app.core.storage import Storage, get_storage
from app.modules.guidelines import schemas, service, source_service
from app.modules.guidelines.rule_help import rule_help

router = APIRouter(prefix="/admin", tags=["guideline-sources"])


@router.get("/rule-help")
def get_rule_help(_: Principal = Depends(current_principal)) -> dict[str, Any]:
    """Kelompok & arti kunci aturan, dan field placeholder, untuk form penyusunan template."""
    return rule_help()


@router.get("/guidelines/{guideline_id}/sources")
def list_sources(guideline_id: uuid.UUID, p: Principal = Depends(current_principal),
                 db: Session = DbSession) -> list[dict[str, Any]]:
    g = service.get_guideline(db, guideline_id)
    service.access.require_scope_role(db, p.user.id, service.READERS, service.scope_of(g), "melihat berkas peraturan")
    return [source_service.source_out(s, f) for s, f in source_service.list_sources(db, g)]


@router.post("/guidelines/{guideline_id}/sources", status_code=status.HTTP_201_CREATED)
async def add_source(guideline_id: uuid.UUID, kind: SourceKind = Form(), file: UploadFile = File(...),
                     p: Principal = Depends(current_principal), db: Session = DbSession,
                     storage: Storage = Depends(get_storage)) -> dict[str, Any]:
    """Unggah berkas peraturan resmi: panduan (PDF teks/scan), contoh template (PDF), atau template Word (.docx)."""
    data = await file.read(source_service.MAX_SOURCE_BYTES + 1)
    s, f = source_service.add_source(db, storage, service.get_guideline(db, guideline_id), kind=kind,
                                     filename=(file.filename or "berkas")[:255], data=data, actor_id=p.user.id)
    return source_service.source_out(s, f)


@router.get("/guideline-sources/{source_id}/file")
def source_file(source_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession,
                storage: Storage = Depends(get_storage)) -> Response:
    s, f, g = source_service.get_source(db, source_id, p.user.id)
    disposition = "inline" if f.mime_type == source_service.PDF else "attachment"
    name = (f.original_filename or f"{g.code}-{s.position}").replace('"', "")
    return Response(storage.get(f.storage_key), media_type=f.mime_type,
                    headers={"Content-Disposition": f'{disposition}; filename="{name}"',
                             "X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=300"})


@router.delete("/guideline-sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(source_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession) -> Response:
    s, f, g = source_service.get_source(db, source_id, p.user.id)
    source_service.delete_source(db, s, f, g, p.user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/guideline-sources/{source_id}/word-suggestions")
def word_suggestions(source_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession,
                     storage: Storage = Depends(get_storage)) -> list[dict[str, Any]]:
    """Nilai yang dibaca dari pengaturan template Word (margin, font, spasi, ...) beserta buktinya — tanpa AI."""
    s, f, g = source_service.get_source(db, source_id, p.user.id)
    return source_service.word_suggestions(db, storage, s, f, g)


@router.post("/guideline-sources/{source_id}/link-rules")
def link_rules(source_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession,
               storage: Storage = Depends(get_storage)) -> dict[str, Any]:
    """Tautkan aturan yang belum punya berkas sumber ke PDF ini & periksa semua kutipannya sekaligus."""
    s, f, g = source_service.get_source(db, source_id, p.user.id)
    return source_service.link_rules_to_source(db, storage, s, f, g, p.user.id)


@router.post("/guidelines/{guideline_id}/check-quote")
def check_quote(guideline_id: uuid.UUID, body: schemas.QuoteCheckIn, p: Principal = Depends(current_principal),
                db: Session = DbSession, storage: Storage = Depends(get_storage)) -> dict[str, Any]:
    """Periksa apakah kutipan ada di halaman berkas sumber (untuk umpan balik langsung di form)."""
    g = service.get_guideline(db, guideline_id)
    service.access.require_scope_role(db, p.user.id, service.READERS, service.scope_of(g), "memeriksa kutipan")
    if body.source_file_id is None:
        raise AppError("Pilih berkas sumber.", code="source_required", status_code=422)
    return source_service.check(db, storage, g, body.source_file_id, body.page, body.quote)
