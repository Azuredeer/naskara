"""Berkas sumber pedoman (tanpa AI): unggah PDF panduan/scan, contoh template PDF, template Word; pemeriksaan
kutipan aturan terhadap teks PDF; usulan nilai dari style template Word."""

import hashlib
import uuid
from collections import OrderedDict
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from uskcore.validate import check_rule_value

from app.core.enums import QuoteCheck, SourceKind
from app.core.errors import AppError, Conflict, NotFound
from app.core.ids import uuid7
from app.core.storage import Storage
from app.modules.access import service as access
from app.modules.audit.service import record
from app.modules.files.models import StoredFile
from app.modules.guidelines import service as gservice
from app.modules.guidelines.models import Guideline, GuidelineRule, GuidelineSource
from app.modules.guidelines.quotes import check_quote
from app.modules.guidelines.sources import SourceDoc, SourceError, load

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
MAX_SOURCE_BYTES = 50 * 1024 * 1024
MAX_SOURCES = 10

# PDF panduan bisa ratusan halaman (pembacaan teks beberapa detik): simpan hasil baca beberapa berkas terakhir.
_CACHE: "OrderedDict[uuid.UUID, SourceDoc]" = OrderedDict()
_CACHE_SIZE = 8


def _detect(data: bytes, filename: str) -> str:
    if data.startswith(b"%PDF-"):
        return PDF
    if data[:2] == b"PK" and filename.lower().endswith(".docx"):
        return DOCX
    raise AppError("Berkas harus PDF atau Word (.docx).", code="unsupported_file", status_code=415)


def read_source(storage: Storage, f: StoredFile, kind: str, position: int = 0) -> SourceDoc:
    cached = _CACHE.get(f.id)
    if cached is not None:
        _CACHE.move_to_end(f.id)
        return cached
    doc = load(position, f.original_filename or f.storage_key, kind, f.mime_type, storage.get(f.storage_key))
    _CACHE[f.id] = doc
    while len(_CACHE) > _CACHE_SIZE:
        _CACHE.popitem(last=False)
    return doc


def list_sources(db: Session, g: Guideline) -> list[tuple[GuidelineSource, StoredFile]]:
    q = (select(GuidelineSource, StoredFile).join(StoredFile, StoredFile.id == GuidelineSource.file_id)
         .where(GuidelineSource.guideline_id == g.id).order_by(GuidelineSource.position))
    return list(db.execute(q).all())


def source_out(s: GuidelineSource, f: StoredFile) -> dict[str, Any]:
    return {"id": s.id, "guideline_id": s.guideline_id, "position": s.position, "kind": s.kind,
            "file_id": f.id, "filename": f.original_filename, "mime_type": f.mime_type, "size_bytes": f.size_bytes,
            "page_count": s.page_count, "scanned_pages": s.scanned_pages, "created_at": s.created_at}


def add_source(db: Session, storage: Storage, g: Guideline, *, kind: SourceKind, filename: str, data: bytes,
               actor_id: uuid.UUID) -> tuple[GuidelineSource, StoredFile]:
    access.require_scope_role(db, actor_id, gservice.EDITORS, gservice.scope_of(g), "mengunggah berkas peraturan")
    if len(data) > MAX_SOURCE_BYTES:
        raise AppError("Berkas melebihi 50 MB.", code="file_too_large", status_code=413)
    mime = _detect(data, filename)
    if (mime == DOCX) != (kind == SourceKind.template_docx):
        raise AppError("Jenis berkas tidak sesuai pilihan (template Word harus .docx; lainnya PDF).",
                       code="kind_mismatch", status_code=422)
    count = db.scalar(select(func.count()).select_from(GuidelineSource).where(GuidelineSource.guideline_id == g.id))
    if count >= MAX_SOURCES:
        raise AppError(f"Maksimal {MAX_SOURCES} berkas per pedoman.", code="too_many_sources", status_code=422)
    try:
        doc = load(0, filename, kind.value, mime, data)   # tolak berkas rusak/terkunci sebelum disimpan
    except SourceError as e:
        raise AppError(f"{filename}: {e}", code="unreadable_file", status_code=422) from e
    position = (db.scalar(select(func.max(GuidelineSource.position)).where(GuidelineSource.guideline_id == g.id))
                or 0) + 1
    key = f"guidelines/{g.code}/{position}-{uuid7()}.{'pdf' if mime == PDF else 'docx'}"
    storage.put(key, data, mime)
    f = StoredFile(bucket=storage.bucket, storage_key=key, purpose="guideline", mime_type=mime, size_bytes=len(data),
                   sha256=hashlib.sha256(data).hexdigest(), original_filename=filename[:255] or None,
                   uploaded_by=actor_id)
    db.add(f)
    db.flush()
    s = GuidelineSource(guideline_id=g.id, position=position, kind=kind, file_id=f.id,
                        page_count=doc.page_count if mime == PDF else None, scanned_pages=len(doc.scanned_pages))
    db.add(s)
    if kind == SourceKind.guideline_pdf and g.file_id is None:
        g.file_id = f.id                         # PDF utama pedoman (dipakai tampilan lama & unduhan)
        g.page_count = g.page_count or doc.page_count
    db.flush()
    _CACHE[f.id] = doc
    record(db, action="guideline.source_added", entity_type="guideline", entity_id=g.id, actor_id=actor_id,
           kind=kind.value, sha256=f.sha256, pages=doc.page_count)
    return s, f


def get_source(db: Session, source_id: uuid.UUID, actor_id: uuid.UUID,
               roles: set | None = None) -> tuple[GuidelineSource, StoredFile, Guideline]:
    s = db.get(GuidelineSource, source_id)
    g = db.get(Guideline, s.guideline_id) if s else None
    if s is None or g is None or not access.has_role(db, actor_id, roles or gservice.READERS, gservice.scope_of(g)):
        raise NotFound("Berkas sumber tidak ditemukan.")
    return s, db.get(StoredFile, s.file_id), g


def delete_source(db: Session, s: GuidelineSource, f: StoredFile, g: Guideline, actor_id: uuid.UUID) -> None:
    access.require_scope_role(db, actor_id, gservice.EDITORS, gservice.scope_of(g), "menghapus berkas peraturan")
    used = db.scalar(select(func.count()).select_from(GuidelineRule).where(GuidelineRule.source_file_id == f.id))
    if used:
        raise Conflict(f"Berkas masih menjadi sumber {used} aturan; ubah sumber aturannya dahulu.",
                       code="source_in_use")
    if g.file_id == f.id:
        g.file_id = None
    db.delete(s)
    db.flush()
    record(db, action="guideline.source_removed", entity_type="guideline", entity_id=g.id, actor_id=actor_id,
           sha256=f.sha256)


def guideline_source_file(db: Session, g: Guideline, file_id: uuid.UUID) -> tuple[GuidelineSource, StoredFile]:
    """Berkas harus termasuk sumber pedoman ini (aturan tidak boleh mengutip berkas pedoman lain)."""
    row = db.execute(select(GuidelineSource, StoredFile).join(StoredFile, StoredFile.id == GuidelineSource.file_id)
                     .where(GuidelineSource.guideline_id == g.id, GuidelineSource.file_id == file_id)).first()
    if row is None:
        raise AppError("Berkas sumber bukan milik pedoman ini.", code="invalid_source_file", status_code=422)
    return row[0], row[1]


def check(db: Session, storage: Storage, g: Guideline, file_id: uuid.UUID | None, page: int | None,
          quote: str | None, method: str | None = None) -> dict[str, Any]:
    """Status kutipan: verified / page_corrected (+ halaman yang benar) / unverifiable / not_found /
    document_style (nilai dari style Word, tanpa kutipan halaman) / None (tidak dapat diperiksa)."""
    if file_id is None or not (quote or "").strip():
        return {"status": None, "page": page}
    s, f = guideline_source_file(db, g, file_id)
    if f.mime_type == DOCX:
        return {"status": QuoteCheck.document_style.value if method == "document_style" else None, "page": page}
    doc = read_source(storage, f, s.kind.value, s.position)
    result = check_quote(doc, page, quote or "")
    return {"status": result.status, "page": result.page}


def word_suggestions(db: Session, storage: Storage, s: GuidelineSource, f: StoredFile,
                     g: Guideline) -> list[dict[str, Any]]:
    if f.mime_type != DOCX:
        raise AppError("Usulan nilai hanya tersedia untuk template Word (.docx).", code="not_docx", status_code=422)
    doc = read_source(storage, f, s.kind.value, s.position)
    current = {r.rule_key: r for r in db.scalars(select(GuidelineRule).where(
        GuidelineRule.guideline_id == g.id, GuidelineRule.status != "deprecated").order_by(GuidelineRule.created_at))}
    out = []
    for fact in doc.style_facts:
        if check_rule_value(fact.rule_key, fact.value):
            continue
        existing = current.get(fact.rule_key)
        out.append({"rule_key": fact.rule_key, "value": fact.value, "evidence": fact.evidence,
                    "existing_rule_id": existing.id if existing else None,
                    "existing_value": existing.candidate_value if existing else None,
                    "same_as_existing": bool(existing and existing.candidate_value == fact.value)})
    return out


def apply_quote_check(db: Session, storage: Storage, g: Guideline, r: GuidelineRule) -> None:
    """Validasi berkas sumber aturan & catat hasil pemeriksaan kutipannya; halaman dikoreksi bila kutipan
    ternyata ada di halaman lain dari berkas yang sama."""
    if r.source_file_id is None:
        r.quote_check = None
        return
    result = check(db, storage, g, r.source_file_id, r.source_page, r.source_quote,
                   r.extraction_method.value if r.extraction_method else None)
    r.quote_check = result["status"]
    if result["status"] == QuoteCheck.page_corrected.value:
        r.source_page = result["page"]
    db.flush()


def link_rules_to_source(db: Session, storage: Storage, s: GuidelineSource, f: StoredFile, g: Guideline,
                         actor_id: uuid.UUID | None, *, physical_pages: bool = False) -> dict[str, Any]:
    """Tautkan semua aturan pedoman yang belum punya berkas sumber (tetapi sudah punya kutipan) ke PDF ini dan
    periksa kutipannya. Nilai & status verifikasi tidak berubah: yang ditambahkan hanya rujukan berkas dan hasil
    pemeriksaan; nomor halaman dikoreksi bila kutipan ditemukan di halaman lain berkas yang sama.
    actor_id None = dijalankan CLI operator (seed), tanpa pemeriksaan peran. physical_pages: nomor halaman aturan
    sudah halaman fisik PDF (seed template-library), sehingga printed_page_offset tidak ditambahkan."""
    if actor_id is not None:
        access.require_scope_role(db, actor_id, gservice.EDITORS, gservice.scope_of(g), "menautkan berkas ke aturan")
    if f.mime_type != PDF:
        raise AppError("Hanya berkas PDF yang dapat dipakai memeriksa kutipan.", code="not_pdf", status_code=422)
    doc = read_source(storage, f, s.kind.value, s.position)
    rules = list(db.scalars(select(GuidelineRule).where(
        GuidelineRule.guideline_id == g.id, GuidelineRule.source_file_id.is_(None),
        GuidelineRule.status != "deprecated", GuidelineRule.source_quote.is_not(None)).order_by(GuidelineRule.code)))
    counts = {k.value: 0 for k in QuoteCheck if k != QuoteCheck.document_style}
    corrected: list[dict[str, Any]] = []
    not_found: list[dict[str, Any]] = []
    # Aturan lama mencatat nomor halaman TERCETAK pedoman; berkas PDF utama memakai selisih printed_page_offset.
    offset = (g.printed_page_offset or 0) if g.file_id == f.id and not physical_pages else 0
    for r in rules:
        if not (r.source_quote or "").strip():
            continue
        result = check_quote(doc, r.source_page, r.source_quote or "", page_offset=offset)
        r.source_file_id, r.quote_check = f.id, result.status
        counts[result.status] = counts.get(result.status, 0) + 1
        if result.status == QuoteCheck.page_corrected.value:
            corrected.append({"code": r.code, "rule_key": r.rule_key, "from": r.source_page, "to": result.page})
        if result.page and result.status in (QuoteCheck.verified.value, QuoteCheck.page_corrected.value):
            r.source_page = result.page        # selalu halaman fisik berkas (yang dibuka penampil PDF)
        elif result.status == QuoteCheck.not_found.value:
            not_found.append({"code": r.code, "rule_key": r.rule_key, "page": r.source_page})
    db.flush()
    record(db, action="guideline.rules_linked_to_source", entity_type="guideline", entity_id=g.id,
           actor_id=actor_id, sha256=f.sha256, rules=len(rules), **counts)
    return {"checked": len(rules), "counts": counts, "corrected": corrected, "not_found": not_found,
            "printed_page_offset": offset}
