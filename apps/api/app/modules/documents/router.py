import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.deps import Principal, current_principal
from app.core.storage import Storage, get_storage
from app.modules.documents import schemas, service

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=list[schemas.DocumentSummary])
def list_documents(p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.list_documents(db, p.user)


@router.post("", response_model=schemas.DocumentOut, status_code=status.HTTP_201_CREATED)
def create_document(body: schemas.DocumentCreate, p: Principal = Depends(current_principal),
                    db: Session = DbSession):
    return service.detail(db, service.create_document(db, p.user, body))


@router.get("/{document_id}", response_model=schemas.DocumentOut)
def get_document(document_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.detail(db, service.get_owned(db, document_id, p.user))


@router.get("/{document_id}/template")
def document_template(document_id: uuid.UUID, p: Principal = Depends(current_principal),
                      db: Session = DbSession) -> dict[str, Any]:
    """Snapshot beku versi template yang dikunci dokumen (struktur + aturan)."""
    return service.pinned_snapshot(db, service.get_owned(db, document_id, p.user))


@router.get("/{document_id}/template-upgrade")
def template_upgrade_info(document_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    """Apakah tersedia versi template yang lebih baru untuk dokumen ini."""
    return service.upgrade_info(db, service.get_owned(db, document_id, p.user))


@router.post("/{document_id}/template-upgrade", response_model=schemas.DocumentOut)
def template_upgrade(document_id: uuid.UUID, body: schemas.UpgradeIn, p: Principal = Depends(current_principal),
                     db: Session = DbSession):
    doc = service.upgrade_template(db, service.get_owned(db, document_id, p.user), p.user, body.base_version)
    return service.detail(db, doc)


@router.patch("/{document_id}", response_model=schemas.SaveResult)
def save_document(document_id: uuid.UUID, body: schemas.DocumentSave, p: Principal = Depends(current_principal),
                  db: Session = DbSession, settings: Settings = Depends(get_settings)):
    """Autosave. `base_version` wajib; 409 bila dokumen sudah diubah di tempat lain (ADR-009)."""
    return service.save(db, service.get_owned(db, document_id, p.user), body, p.user, settings)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession,
                    storage: Storage = Depends(get_storage)):
    from app.modules.rendering.service import drop_warm

    doc = service.get_owned(db, document_id, p.user)
    service.delete_document(db, doc, p.user)
    drop_warm(storage, doc.id, doc.template_version_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{document_id}/validation", response_model=schemas.ValidationOut)
def validation(document_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.validation(db, service.get_owned(db, document_id, p.user))


@router.get("/{document_id}/revisions", response_model=list[schemas.RevisionOut])
def list_revisions(document_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.list_revisions(db, service.get_owned(db, document_id, p.user))


@router.post("/{document_id}/revisions", response_model=schemas.RevisionOut, status_code=status.HTTP_201_CREATED)
def create_revision(document_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.create_manual_revision(db, service.get_owned(db, document_id, p.user), p.user)


@router.get("/{document_id}/revisions/{revision_id}", response_model=schemas.RevisionDetail)
def get_revision(document_id: uuid.UUID, revision_id: uuid.UUID, p: Principal = Depends(current_principal),
                 db: Session = DbSession):
    return service.get_revision(db, service.get_owned(db, document_id, p.user), revision_id)


@router.post("/{document_id}/revisions/{revision_id}/restore", response_model=schemas.DocumentOut)
def restore_revision(document_id: uuid.UUID, revision_id: uuid.UUID, body: schemas.RestoreIn,
                     p: Principal = Depends(current_principal), db: Session = DbSession):
    doc = service.get_owned(db, document_id, p.user)
    rev = service.get_revision(db, doc, revision_id)
    return service.detail(db, service.restore_revision(db, doc, rev, body.base_version, p.user))


@router.get("/{document_id}/assets", response_model=list[schemas.AssetOut])
def list_assets(document_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.list_assets(db, service.get_owned(db, document_id, p.user))


@router.post("/{document_id}/assets", response_model=schemas.AssetOut, status_code=status.HTTP_201_CREATED)
async def upload_asset(document_id: uuid.UUID, file: UploadFile = File(...),
                       p: Principal = Depends(current_principal), db: Session = DbSession,
                       storage: Storage = Depends(get_storage), settings: Settings = Depends(get_settings)):
    doc = service.get_owned(db, document_id, p.user)
    data = await file.read(settings.max_asset_bytes + 1)
    return service.upload_asset(db, doc, data, file.filename, p.user, storage, settings)


@router.get("/{document_id}/assets/{asset_id}/file")
def asset_file(document_id: uuid.UUID, asset_id: uuid.UUID, p: Principal = Depends(current_principal),
               db: Session = DbSession, storage: Storage = Depends(get_storage)) -> Response:
    _, f = service.get_asset(db, service.get_owned(db, document_id, p.user), asset_id)
    return Response(storage.get(f.storage_key), media_type=f.mime_type,
                    headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})


@router.delete("/{document_id}/assets/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(document_id: uuid.UUID, asset_id: uuid.UUID, p: Principal = Depends(current_principal),
                 db: Session = DbSession):
    service.delete_asset(db, service.get_owned(db, document_id, p.user), asset_id, p.user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
