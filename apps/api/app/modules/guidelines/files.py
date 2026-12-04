"""Upload file institusi: aset (logo) dan PDF pedoman. File disimpan di object storage (stored_files)."""

import hashlib
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.deps import Principal, current_principal
from app.core.enums import AppRole, ScopeType
from app.core.errors import AppError, NotFound
from app.core.ids import uuid7
from app.core.storage import Storage, get_storage
from app.modules.access import service as access
from app.modules.audit.service import record
from app.modules.documents.service import sanitize_image
from app.modules.files.models import StoredFile
from app.modules.guidelines import service as gservice
from app.modules.guidelines.models import InstitutionAsset

router = APIRouter(prefix="/admin", tags=["institution-files"])
EDITORS = {AppRole.template_admin}
MAX_GUIDELINE_BYTES = 50 * 1024 * 1024


class InstitutionAssetOut(BaseModel):
    id: uuid.UUID
    scope_type: ScopeType
    scope_id: uuid.UUID | None
    asset_key: str
    mime_type: str
    size_bytes: int
    original_filename: str | None
    created_at: datetime


def _out(a: InstitutionAsset, f: StoredFile) -> InstitutionAssetOut:
    return InstitutionAssetOut(id=a.id, scope_type=a.scope_type, scope_id=a.scope_id, asset_key=a.asset_key,
                               mime_type=f.mime_type, size_bytes=f.size_bytes, original_filename=f.original_filename,
                               created_at=a.created_at)


def put_institution_asset(db: Session, storage: Storage, settings: Settings, *, scope: access.Scope, asset_key: str,
                          data: bytes, filename: str | None, actor_id: uuid.UUID | None) -> InstitutionAsset:
    clean, mime, ext, *_ = sanitize_image(data, settings)
    key = f"institution/{scope.type.value}/{scope.id or 'global'}/{asset_key}-{uuid7()}.{ext}"
    storage.put(key, clean, mime)
    f = StoredFile(bucket=storage.bucket, storage_key=key, purpose="institution_asset", mime_type=mime,
                   size_bytes=len(clean), sha256=hashlib.sha256(clean).hexdigest(),
                   original_filename=(filename or "")[:255] or None, uploaded_by=actor_id)
    db.add(f)
    db.flush()
    a = db.scalar(select(InstitutionAsset).where(InstitutionAsset.scope_type == scope.type,
                                                 InstitutionAsset.scope_id.is_(None) if scope.id is None
                                                 else InstitutionAsset.scope_id == scope.id,
                                                 InstitutionAsset.asset_key == asset_key))
    if a is None:
        a = InstitutionAsset(scope_type=scope.type, scope_id=scope.id, asset_key=asset_key, file_id=f.id)
        db.add(a)
    else:
        a.file_id = f.id  # file lama tetap ada (render lama tetap dapat diverifikasi)
    db.flush()
    record(db, action="institution_asset.uploaded", entity_type="institution_asset", entity_id=a.id,
           actor_id=actor_id, asset_key=asset_key, sha256=f.sha256)
    return a


@router.get("/institution-assets", response_model=list[InstitutionAssetOut])
def list_assets(p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    rows = db.execute(select(InstitutionAsset, StoredFile).join(StoredFile, StoredFile.id == InstitutionAsset.file_id)
                      .order_by(InstitutionAsset.asset_key))
    return [_out(a, f) for a, f in rows
            if access.has_role(db, p.user.id, gservice.READERS, access.Scope(a.scope_type, a.scope_id))]


@router.post("/institution-assets", response_model=InstitutionAssetOut, status_code=status.HTTP_201_CREATED)
async def upload_asset(asset_key: str = Form(pattern=r"^[a-z0-9-]{1,40}$"), scope_type: ScopeType = Form(),
                       scope_id: uuid.UUID | None = Form(default=None), file: UploadFile = File(...),
                       p: Principal = Depends(current_principal), db: Session = Depends(get_db),
                       storage: Storage = Depends(get_storage), settings: Settings = Depends(get_settings)):
    scope = access.Scope(scope_type, scope_id)
    access.validate_scope(db, scope)
    access.require_scope_role(db, p.user.id, EDITORS, scope, "mengunggah aset institusi")
    data = await file.read(settings.max_asset_bytes + 1)
    a = put_institution_asset(db, storage, settings, scope=scope, asset_key=asset_key, data=data,
                              filename=file.filename, actor_id=p.user.id)
    return _out(a, db.get(StoredFile, a.file_id))


@router.get("/institution-assets/{asset_id}/file")
def asset_file(asset_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = Depends(get_db),
               storage: Storage = Depends(get_storage)) -> Response:
    a = db.get(InstitutionAsset, asset_id)
    if a is None or not access.has_role(db, p.user.id, gservice.READERS, access.Scope(a.scope_type, a.scope_id)):
        raise NotFound("Aset tidak ditemukan.")
    f = db.get(StoredFile, a.file_id)
    return Response(storage.get(f.storage_key), media_type=f.mime_type, headers={"X-Content-Type-Options": "nosniff"})


@router.post("/guidelines/{guideline_id}/file", status_code=status.HTTP_201_CREATED)
async def upload_guideline_file(guideline_id: uuid.UUID, file: UploadFile = File(...),
                                p: Principal = Depends(current_principal), db: Session = Depends(get_db),
                                storage: Storage = Depends(get_storage)) -> dict:
    g = gservice.get_guideline(db, guideline_id)
    access.require_scope_role(db, p.user.id, EDITORS, gservice.scope_of(g), "mengunggah PDF pedoman")
    data = await file.read(MAX_GUIDELINE_BYTES + 1)
    if len(data) > MAX_GUIDELINE_BYTES:
        raise AppError("PDF melebihi 50 MB.", code="file_too_large", status_code=413)
    if not data.startswith(b"%PDF-"):
        raise AppError("File harus berupa PDF.", code="unsupported_file", status_code=415)
    key = f"guidelines/{g.code}/{uuid7()}.pdf"
    storage.put(key, data, "application/pdf")
    f = StoredFile(bucket=storage.bucket, storage_key=key, purpose="guideline", mime_type="application/pdf",
                   size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                   original_filename=(file.filename or "")[:255] or None, uploaded_by=p.user.id)
    db.add(f)
    db.flush()
    g.file_id = f.id
    record(db, action="guideline.file_uploaded", entity_type="guideline", entity_id=g.id, actor_id=p.user.id,
           sha256=f.sha256, bytes=len(data))
    return {"file_id": str(f.id), "sha256": f.sha256, "size_bytes": len(data)}


@router.get("/guidelines/{guideline_id}/file")
def guideline_file(guideline_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = Depends(get_db),
                   storage: Storage = Depends(get_storage)) -> Response:
    g = gservice.get_guideline(db, guideline_id)
    access.require_scope_role(db, p.user.id, gservice.READERS, gservice.scope_of(g), "melihat PDF pedoman")
    if g.file_id is None:
        raise NotFound("PDF pedoman belum diunggah.")
    f = db.get(StoredFile, g.file_id)
    return Response(storage.get(f.storage_key), media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{g.code}.pdf"',
                             "X-Content-Type-Options": "nosniff"})
