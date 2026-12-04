"""Pustaka referensi milik pengguna (bib_references). Dipakai node `citation` di semua dokumen pemiliknya."""

import json
import uuid
from datetime import UTC, datetime
from functools import cache
from typing import Any

from jsonschema import Draft202012Validator
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from uskcore.paths import schema_dir

from app.core.errors import AppError, Conflict, NotFound
from app.modules.auth.models import User
from app.modules.documents.models import BibReference, Document, DocumentCitation
from app.modules.references import schemas

FIELDS = ("type", "title", "authors", "year", "container_title", "publisher", "volume", "issue", "pages", "doi",
          "url", "accessed_on")


def reference_dict(r: BibReference) -> dict[str, Any]:
    """Baris bib_references -> bentuk reference.schema.json (dipakai generator .bib)."""
    d: dict[str, Any] = {"id": str(r.id), "type": r.type.value if hasattr(r.type, "value") else r.type,
                         "title": r.title, "authors": r.authors, "year": r.year}
    kind = d["type"]
    if r.container_title:
        d["booktitle" if kind == "inproceedings" else "journal"] = r.container_title
    if r.publisher:
        d["institution" if kind in ("report", "thesis") else "publisher"] = r.publisher
    for f in ("volume", "issue", "pages", "doi", "url"):
        if getattr(r, f):
            d[f] = getattr(r, f)
    if r.accessed_on:
        d["urldate"] = r.accessed_on.isoformat()
    return d


@cache
def _validator() -> Draft202012Validator:
    return Draft202012Validator(json.loads((schema_dir() / "reference.schema.json").read_text(encoding="utf-8")))


def reference_errors(refs: list[dict[str, Any]]) -> list[str]:
    return [f"{'/'.join(map(str, list(e.absolute_path)[1:])) or 'referensi'}: {e.message[:200]}"
            for e in sorted(_validator().iter_errors(refs), key=lambda e: list(e.absolute_path))]


def _validate(r: BibReference) -> None:
    errors = reference_errors([reference_dict(r)])
    if errors:
        raise AppError("Data referensi tidak valid.", code="invalid_reference", details=errors, status_code=422)


def get_owned(db: Session, reference_id: uuid.UUID, user: User) -> BibReference:
    r = db.get(BibReference, reference_id)
    if r is None or r.owner_id != user.id or r.deleted_at is not None:
        raise NotFound("Referensi tidak ditemukan.")
    return r


def list_references(db: Session, user: User, q: str | None) -> list[BibReference]:
    stmt = select(BibReference).where(BibReference.owner_id == user.id, BibReference.deleted_at.is_(None))
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(func.lower(BibReference.title).like(like),
                              func.lower(func.cast(BibReference.authors, type_=BibReference.title.type)).like(like),
                              func.cast(BibReference.year, type_=BibReference.title.type).like(like)))
    return list(db.scalars(stmt.order_by(BibReference.year.desc(), BibReference.title)))


def _save(db: Session, r: BibReference) -> BibReference:
    _validate(r)
    try:
        with db.begin_nested():
            db.add(r)
            db.flush()
    except IntegrityError as e:
        raise Conflict("Referensi dengan DOI ini sudah ada di pustaka Anda.", code="duplicate_doi") from e
    return r


def create(db: Session, user: User, body: schemas.ReferenceIn) -> BibReference:
    data = body.model_dump()
    return _save(db, BibReference(owner_id=user.id, **{k: data[k] for k in FIELDS}, extra={}))


def update(db: Session, r: BibReference, body: schemas.ReferenceIn) -> BibReference:
    data = body.model_dump()
    for k in FIELDS:
        setattr(r, k, data[k])
    r.updated_at = datetime.now(UTC)
    return _save(db, r)


def usage(db: Session, r: BibReference) -> list[dict[str, Any]]:
    rows = db.execute(select(Document.id, Document.title, func.count())
                      .join(DocumentCitation, DocumentCitation.document_id == Document.id)
                      .where(DocumentCitation.reference_id == r.id, Document.deleted_at.is_(None))
                      .group_by(Document.id, Document.title))
    return [{"document_id": d, "title": t, "citations": n} for d, t, n in rows]


def delete(db: Session, r: BibReference) -> None:
    used = usage(db, r)
    if used:
        raise Conflict("Referensi masih dikutip; hapus sitasinya terlebih dahulu.", code="reference_in_use",
                       details=[f"{u['title']} ({u['citations']} sitasi)" for u in used])
    r.deleted_at = datetime.now(UTC)
