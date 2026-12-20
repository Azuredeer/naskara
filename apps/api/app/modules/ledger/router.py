import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Response, UploadFile
from sqlalchemy.orm import Session

from app.core import crypto
from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.deps import Principal, current_principal, require_role
from app.core.enums import AppRole
from app.core.errors import AppError, NotFound
from app.modules.documents import service as docs
from app.modules.ledger import service
from app.modules.ledger.models import LedgerAnchor, LedgerBlock

router = APIRouter(tags=["ledger"])
MAX_PDF_BYTES = 60 * 1024 * 1024


@router.get("/ledger/public-key")
def public_key() -> dict[str, str]:
    """Kunci publik penanda tangan blok, untuk pemeriksaan mandiri di luar server."""
    return {"algorithm": "Ed25519", "public_key": crypto.b64e(crypto.public_key_bytes()), "signer": crypto.signer_id()}


@router.get("/ledger/status")
def ledger_status(db: Session = DbSession) -> dict[str, Any]:
    return service.status(db)


@router.get("/ledger/blocks/{seq}.json")
def block_json(seq: int, db: Session = DbSession) -> Response:
    """JSON kanonik blok: SHA-256 berkas ini = hash blok (dipakai bersama berkas .ots)."""
    b = db.get(LedgerBlock, seq)
    if b is None:
        raise NotFound("Blok tidak ditemukan.")
    return Response(service.block_bytes(b), media_type="application/json", headers={
        "Content-Disposition": f'attachment; filename="naskara-blok-{seq}.json"',
        "X-Block-Hash": b.block_hash, "X-Block-Signature": b.signature})


@router.get("/ledger/anchors/{anchor_id}.ots")
def anchor_ots(anchor_id: uuid.UUID, db: Session = DbSession) -> Response:
    a = db.get(LedgerAnchor, anchor_id)
    if a is None or a.status != "submitted" or a.proof is None:
        raise NotFound("Bukti cap waktu tidak ditemukan.")
    return Response(service.ots_file(a), media_type="application/octet-stream", headers={
        "Content-Disposition": f'attachment; filename="naskara-blok-{a.block_seq}.json.ots"'})


@router.post("/verify/pdf")
async def verify_pdf(file: UploadFile = File(...), db: Session = DbSession) -> dict[str, Any]:
    data = await file.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise AppError("Berkas terlalu besar (maksimal 60 MB).", code="file_too_large", status_code=413)
    if not data.startswith(b"%PDF"):
        raise AppError("Berkas bukan PDF.", code="not_pdf", status_code=422)
    return service.verify_pdf(db, data)


@router.get("/documents/{document_id}/integrity")
def document_integrity(document_id: uuid.UUID, p: Principal = Depends(current_principal),
                       db: Session = DbSession) -> dict[str, Any]:
    return service.document_integrity(db, docs.get_owned(db, document_id, p.user))


@router.get("/admin/ledger/verify")
def admin_verify(_: Principal = Depends(require_role(AppRole.super_admin)), db: Session = DbSession) -> dict[str, Any]:
    r = service.verify_chain(db)
    return {**service.status(db), "chain": {"ok": r.ok, "blocks": r.blocks, "problem": r.problem, "bad_seq": r.bad_seq}}


@router.post("/admin/ledger/anchor")
def admin_anchor(_: Principal = Depends(require_role(AppRole.super_admin)), db: Session = DbSession,
                 settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    a = service.anchor_head(db, settings, force=True)
    return {"anchored": a is not None, **service.status(db)}
