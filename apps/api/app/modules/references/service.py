"""Pustaka referensi milik pengguna (bib_references). Dipakai node `citation` di semua dokumen pemiliknya."""

import json
import re
import uuid
from datetime import UTC, datetime
from functools import cache
from typing import Any

from jsonschema import Draft202012Validator
from pydantic import ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from uskcore.paths import schema_dir

from app.core import ratelimit
from app.core.config import Settings
from app.core.errors import AppError, Conflict, NotFound
from app.modules.audit.service import record
from app.modules.auth.models import User
from app.modules.documents.models import BibReference, Document, DocumentCitation
from app.modules.references import bibtex, crossref, schemas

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


# --- impor (BibTeX) & pencarian DOI --------------------------------------------------------------

def _dup_key(title: str, year: int | None) -> str:
    return re.sub(r"[^0-9a-z]+", "", title.lower()) + f"|{year}"


def _library_index(db: Session, user: User) -> tuple[dict[str, uuid.UUID], dict[str, uuid.UUID]]:
    by_doi: dict[str, uuid.UUID] = {}
    by_title: dict[str, uuid.UUID] = {}
    rows = db.execute(select(BibReference.id, BibReference.doi, BibReference.title, BibReference.year)
                      .where(BibReference.owner_id == user.id, BibReference.deleted_at.is_(None)))
    for rid, doi, title, year in rows:
        if doi:
            by_doi[doi.lower()] = rid
        by_title[_dup_key(title, year)] = rid
    return by_doi, by_title


def _check_reference(data: dict[str, Any]) -> tuple[schemas.ReferenceIn | None, list[str]]:
    """Validasi seperti saat menyimpan (ReferenceIn + reference.schema.json)."""
    try:
        body = schemas.ReferenceIn.model_validate(data)
    except ValidationError as e:
        return None, [f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()][:5]
    row = BibReference(id=uuid.uuid4(), **{k: body.model_dump()[k] for k in FIELDS})
    errors = reference_errors([reference_dict(row)])
    return (None, errors[:5]) if errors else (body, [])


def preview_bibtex(db: Session, user: User, text: str) -> dict[str, Any]:
    try:
        entries = bibtex.parse(text)
    except bibtex.BibtexError as e:
        raise AppError(f"Berkas BibTeX tidak dapat dibaca: {e}", code="invalid_bibtex", status_code=422) from e
    by_doi, by_title = _library_index(db, user)
    seen_doi: set[str] = set()
    seen_title: set[str] = set()
    items = []
    for e in entries:
        item: dict[str, Any] = {"key": e.key, "line": e.line, "bibtex_type": e.bibtex_type, "reference": e.reference,
                                "errors": list(e.errors), "warnings": list(e.warnings), "duplicate_of": None}
        body = None
        if not e.errors and e.reference is not None:
            body, errs = _check_reference(e.reference)
            item["errors"] += errs
        if body is None:
            item["status"] = "invalid"
        else:
            ref = body.model_dump(mode="json")
            item["reference"] = ref
            doi = (ref.get("doi") or "").lower()
            tkey = _dup_key(ref["title"], ref["year"])
            existing = by_doi.get(doi) if doi else None
            existing = existing or by_title.get(tkey)
            if existing or (doi and doi in seen_doi) or tkey in seen_title:
                item["status"] = "duplicate"
                item["duplicate_of"] = existing
            else:
                item["status"] = "ok"
            if doi:
                seen_doi.add(doi)
            seen_title.add(tkey)
        items.append(item)
    count = {s: sum(1 for i in items if i["status"] == s) for s in ("ok", "duplicate", "invalid")}
    return {"items": items, "ok": count["ok"], "duplicates": count["duplicate"], "invalid": count["invalid"]}


def import_references(db: Session, user: User, refs: list[schemas.ReferenceIn]) -> dict[str, Any]:
    """Simpan banyak referensi sekaligus; yang duplikat (DOI/judul+tahun) dilewati, bukan menggagalkan semuanya."""
    by_doi, by_title = _library_index(db, user)
    created, skipped = [], []
    for body in refs:
        data = body.model_dump()
        doi = (data.get("doi") or "").lower()
        tkey = _dup_key(data["title"], data["year"])
        if (doi and doi in by_doi) or tkey in by_title:
            skipped.append(f"{data['title'][:80]} ({data['year']}): sudah ada di pustaka")
            continue
        r = _save(db, BibReference(owner_id=user.id, **{k: data[k] for k in FIELDS}, extra={"source": "bibtex"}))
        created.append(r)
        if doi:
            by_doi[doi] = r.id
        by_title[tkey] = r.id
    record(db, action="references.imported", entity_type="user", entity_id=user.id, actor_id=user.id,
           created=len(created), skipped=len(skipped))
    return {"created": created, "skipped": skipped}


def lookup_doi(db: Session, settings: Settings, user: User, raw: str) -> dict[str, Any]:
    if not settings.crossref_enabled:
        raise AppError("Pencarian DOI tidak diaktifkan di server ini. Isi data referensi secara manual.",
                       code="doi_lookup_disabled", status_code=404)
    doi = crossref.normalize_doi(raw)
    ratelimit.check_doi_lookup(db, actor_id=user.id, per_hour=settings.doi_lookup_max_per_user_per_hour)
    record(db, action="references.doi_lookup", entity_type="user", entity_id=user.id, actor_id=user.id, doi=doi)
    db.commit()  # hitungan batas laju tetap tercatat walau Crossref gagal (respons error me-rollback request)
    by_doi, _ = _library_index(db, user)
    ref = crossref.lookup(settings, doi)
    body, errors = _check_reference(ref)
    return {"reference": body.model_dump(mode="json") if body else ref, "errors": errors,
            "duplicate_of": by_doi.get(doi.lower())}
