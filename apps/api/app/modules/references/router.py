import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from uskcore.mathguard import MathError, check_math
from uskcore.numbering import numbering

from app.core.db import get_db
from app.core.deps import Principal, current_principal
from app.modules.documents import service as docs
from app.modules.references import schemas, service

router = APIRouter(tags=["academic"])


@router.get("/references", response_model=list[schemas.ReferenceOut])
def list_references(q: str | None = Query(default=None, max_length=100), p: Principal = Depends(current_principal),
                    db: Session = Depends(get_db)):
    return service.list_references(db, p.user, q)


@router.post("/references", response_model=schemas.ReferenceOut, status_code=status.HTTP_201_CREATED)
def create_reference(body: schemas.ReferenceIn, p: Principal = Depends(current_principal),
                     db: Session = Depends(get_db)):
    return service.create(db, p.user, body)


@router.get("/references/{reference_id}", response_model=schemas.ReferenceOut)
def get_reference(reference_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    return service.get_owned(db, reference_id, p.user)


@router.put("/references/{reference_id}", response_model=schemas.ReferenceOut)
def update_reference(reference_id: uuid.UUID, body: schemas.ReferenceIn, p: Principal = Depends(current_principal),
                     db: Session = Depends(get_db)):
    return service.update(db, service.get_owned(db, reference_id, p.user), body)


@router.get("/references/{reference_id}/usage", response_model=list[schemas.UsageOut])
def reference_usage(reference_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    return service.usage(db, service.get_owned(db, reference_id, p.user))


@router.delete("/references/{reference_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reference(reference_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    service.delete(db, service.get_owned(db, reference_id, p.user))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/documents/{document_id}/numbering")
def document_numbering(document_id: uuid.UUID, p: Principal = Depends(current_principal),
                       db: Session = Depends(get_db)) -> dict[str, dict]:
    """Nomor yang akan dicetak (bab, subjudul, tabel, gambar, persamaan, lampiran) untuk konten head."""
    doc = docs.get_owned(db, document_id, p.user)
    return numbering(doc.content_json, docs.pinned_snapshot(db, doc))


class MathIn(BaseModel):
    latex: str = Field(max_length=2000)


@router.post("/math/check")
def math_check(body: MathIn, _: Principal = Depends(current_principal)) -> dict:
    """Validasi persamaan saat mengetik (allowlist yang sama dengan renderer)."""
    try:
        check_math(body.latex)
        return {"ok": True, "error": None}
    except MathError as e:
        return {"ok": False, "error": str(e)}
