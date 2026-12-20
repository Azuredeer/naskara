"""Dokumen mahasiswa: buat dari template published, autosave dengan optimistic concurrency (ADR-009),
revisi append-only, validasi dua lapis (uskcore.document), dan aset gambar."""

import hashlib
import io
import secrets
import string
import uuid
from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from typing import Any

from PIL import Image, UnidentifiedImageError
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session, defer
from sqlalchemy.orm.attributes import set_committed_value
from uskcore.canonical import canonical_json
from uskcore.document import document_progress, document_schema_version, iter_nodes, validate_complete, validate_draft

from app.core.config import Settings
from app.core.enums import RevisionReason, VersionStatus
from app.core.errors import AppError, Conflict, NotFound
from app.core.ids import uuid7
from app.core.storage import Storage
from app.modules.audit.service import record
from app.modules.auth.models import User
from app.modules.documents import schemas
from app.modules.documents.models import BibReference, Document, DocumentAsset, DocumentCitation, DocumentRevision
from app.modules.files.models import StoredFile
from app.modules.ledger import service as ledger
from app.modules.org.models import StudyProgram
from app.modules.templates.models import Template, TemplateVersion

_ALPHABET = string.ascii_letters + string.digits


def new_id(prefix: str = "") -> str:
    """ID node stabil (pola schema: [A-Za-z0-9_-]{1,64})."""
    return prefix + "".join(secrets.choice(_ALPHABET) for _ in range(10))


# --- akses ---------------------------------------------------------------------------------------

def get_owned(db: Session, document_id: uuid.UUID, user: User) -> Document:
    """Dokumen hanya dapat diakses pemiliknya. Dokumen orang lain dijawab 404 (tidak membocorkan keberadaan)."""
    doc = db.get(Document, document_id)
    if doc is None or doc.deleted_at is not None or doc.owner_id != user.id:
        raise NotFound("Dokumen tidak ditemukan.")
    return doc


def pinned_snapshot(db: Session, doc: Document) -> dict[str, Any]:
    v = db.get(TemplateVersion, doc.template_version_id)
    assert v is not None and v.resolved_config_json is not None
    return v.resolved_config_json


# Progres dokumen dihitung dari isi lengkap (didekripsi) — mahal untuk daftar/dasbor. Hasilnya di-cache per
# (dokumen, head_version, versi template): setiap perubahan isi menaikkan head_version, jadi cache tidak basi.
_PROGRESS_CACHE: OrderedDict[tuple[uuid.UUID, int, uuid.UUID], Any] = OrderedDict()
_PROGRESS_CACHE_MAX = 4096


def _progress(doc: Document, v: TemplateVersion) -> Any:
    if v.resolved_config_json is None:
        return None
    key = (doc.id, doc.head_version, v.id)
    hit = _PROGRESS_CACHE.get(key)
    if hit is not None:
        _PROGRESS_CACHE.move_to_end(key)
        return hit
    value = document_progress(doc.content_json, v.resolved_config_json)
    _PROGRESS_CACHE[key] = value
    if len(_PROGRESS_CACHE) > _PROGRESS_CACHE_MAX:
        _PROGRESS_CACHE.popitem(last=False)
    return value


def _summary_fields(db: Session, doc: Document) -> dict[str, Any]:
    v = db.get(TemplateVersion, doc.template_version_id)
    t = db.get(Template, v.template_id) if v else None
    progress = _progress(doc, v) if v is not None else None
    return {"template_code": t.code if t else "", "template_name": t.name if t else "",
            "template_version": v.version if v else "", "progress": progress}


def summary(db: Session, doc: Document) -> schemas.DocumentSummary:
    return schemas.DocumentSummary.model_validate({**_doc_dict(doc), **_summary_fields(db, doc)})


def detail(db: Session, doc: Document) -> schemas.DocumentOut:
    return schemas.DocumentOut.model_validate({**_doc_dict(doc), **_summary_fields(db, doc),
                                               "schema_version": doc.schema_version, "content": doc.content_json})


def _doc_dict(doc: Document) -> dict[str, Any]:
    return {k: getattr(doc, k) for k in ("id", "title", "status", "template_version_id", "head_version",
                                          "created_at", "updated_at", "last_saved_at")}


def list_documents(db: Session, user: User) -> list[schemas.DocumentSummary]:
    # Isi terenkripsi tidak dimuat; hanya didekripsi bila progresnya belum ada di cache.
    docs = db.scalars(select(Document).options(defer(Document.content_json))
                      .where(Document.owner_id == user.id, Document.deleted_at.is_(None))
                      .order_by(Document.updated_at.desc()))
    return [summary(db, d) for d in docs]


# --- buat ----------------------------------------------------------------------------------------

def _section_content(item: dict) -> dict[str, Any]:
    blocks: list[dict] = []
    for h in item.get("default_headings") or []:
        blocks.append({"type": "heading", "attrs": {"id": new_id("h"), "level": 1},
                       "content": [{"type": "text", "text": h}]})
        blocks.append({"type": "paragraph", "attrs": {"id": new_id("p")}})
    return {"type": "doc", "content": blocks or [{"type": "paragraph", "attrs": {"id": new_id("p")}}]}


def initial_content(snapshot: dict, user: User, title: str, study_program: StudyProgram | None,
                    template_version_id: uuid.UUID) -> dict[str, Any]:
    meta = snapshot["template"]
    metadata: dict[str, Any] = {
        "title": title, "author": user.display_name, "student_id": user.student_id,
        "university": meta.get("university"), "faculty": meta.get("faculty"),
        "study_program": study_program.name if study_program else meta.get("study_program"),
        "degree": study_program.degree_title if study_program else None,
        "year": datetime.now(UTC).year, "supervisors": [], "keywords_id": [], "keywords_en": [],
    }
    sections = []
    for item in snapshot["structure"]:
        if item["kind"] != "editable" or not (item.get("required") or item.get("min", 0) > 0):
            continue
        for _ in range(max(item.get("min", 1), 1)):
            sections.append({"id": new_id("s"), "section_key": item["key"], "title": item.get("title"),
                             "content": _section_content(item)})
    return {"schema_version": document_schema_version(), "template_version_id": str(template_version_id),
            "metadata": {k: v for k, v in metadata.items() if v is not None}, "sections": sections}


def create_document(db: Session, user: User, body: schemas.DocumentCreate) -> Document:
    v = db.get(TemplateVersion, body.template_version_id)
    if v is None or v.status != VersionStatus.published or v.resolved_config_json is None:
        raise AppError("Template harus berupa versi yang sudah terbit.", code="template_not_published",
                       status_code=422)
    t = db.get(Template, v.template_id)
    if t is None or t.is_base:
        raise AppError("Base template tidak dapat dipakai langsung untuk dokumen.", code="base_template",
                       status_code=422)
    sp = db.get(StudyProgram, user.study_program_id) if user.study_program_id else None
    title = (body.title or "").strip() or "Judul tugas akhir"
    content = initial_content(v.resolved_config_json, user, title, sp, v.id)
    doc = Document(owner_id=user.id, template_version_id=v.id, study_program_id=user.study_program_id, title=title,
                   schema_version=content["schema_version"], content_json=content, head_version=1,
                   last_saved_at=datetime.now(UTC))
    db.add(doc)
    db.flush()
    _create_revision(db, doc, RevisionReason.manual, user.id)
    record(db, action="document.created", entity_type="document", entity_id=doc.id, actor_id=user.id,
           template_version_id=str(v.id))
    return doc


# --- simpan --------------------------------------------------------------------------------------

def _known_ids(db: Session, doc: Document) -> tuple[set[str], set[str]]:
    assets = {str(i) for i in db.scalars(select(DocumentAsset.id).where(
        DocumentAsset.document_id == doc.id, DocumentAsset.deleted_at.is_(None)))}
    refs = {str(i) for i in db.scalars(select(BibReference.id).where(
        BibReference.owner_id == doc.owner_id, BibReference.deleted_at.is_(None)))}
    return assets, refs


def _normalize(doc: Document, content: dict[str, Any]) -> dict[str, Any]:
    # Versi template & schema ditentukan server, bukan klien.
    return {**content, "template_version_id": str(doc.template_version_id), "schema_version": doc.schema_version}


def save(db: Session, doc: Document, body: schemas.DocumentSave, user: User, settings: Settings) -> schemas.SaveResult:
    content = _normalize(doc, body.content)
    assets, refs = _known_ids(db, doc)
    report = validate_draft(content, pinned_snapshot(db, doc), asset_ids=assets, reference_ids=refs)
    if not report.ok:
        raise AppError("Dokumen tidak dapat disimpan.", code="invalid_document", details=report.errors,
                       status_code=422)
    now = datetime.now(UTC)
    title = (content["metadata"].get("title") or doc.title).strip()[:500] or doc.title
    res = db.execute(update(Document)
                     .where(Document.id == doc.id, Document.head_version == body.base_version)
                     .values(content_json=content, head_version=Document.head_version + 1, title=title,
                             last_saved_at=now, updated_at=now)
                     .returning(Document.head_version)
                     .execution_options(synchronize_session=False))
    new_version = res.scalar_one_or_none()
    if new_version is None:
        db.refresh(doc)
        raise Conflict("Dokumen sudah diubah di tempat lain (tab atau perangkat lain).", code="version_conflict",
                       details={"head_version": doc.head_version, "content": doc.content_json})
    # Nilai baru sudah diketahui: isi objek tanpa membaca (dan mendekripsi) ulang baris dari database.
    for k, v in (("content_json", content), ("head_version", new_version), ("title", title),
                 ("last_saved_at", now), ("updated_at", now)):
        set_committed_value(doc, k, v)
    _rebuild_citations(db, doc)
    created = _periodic_revision(db, doc, user, settings)
    return schemas.SaveResult(head_version=new_version, last_saved_at=now, revision_created=created)


def _rebuild_citations(db: Session, doc: Document) -> None:
    db.execute(delete(DocumentCitation).where(DocumentCitation.document_id == doc.id))
    rows: dict[tuple[str, str], str | None] = {}
    for sec in doc.content_json["sections"]:
        block_id = sec["id"]
        for node in iter_nodes(sec["content"]["content"]):
            nid = (node.get("attrs") or {}).get("id")
            if nid:
                block_id = nid
            if node.get("type") == "citation":
                for rid in node["attrs"]["reference_ids"]:
                    rows[(block_id, rid)] = node["attrs"].get("locator")
    for (node_id, rid), locator in rows.items():
        db.add(DocumentCitation(document_id=doc.id, node_id=node_id, reference_id=uuid.UUID(rid), locator=locator))
    db.flush()


def _sha(content: dict) -> str:
    return hashlib.sha256(canonical_json(content).encode("utf-8")).hexdigest()


def _latest_revision(db: Session, doc: Document) -> DocumentRevision | None:
    return db.scalar(select(DocumentRevision).where(DocumentRevision.document_id == doc.id)
                     .order_by(DocumentRevision.revision_no.desc()).limit(1))


def _create_revision(db: Session, doc: Document, reason: RevisionReason, user_id: uuid.UUID | None,
                     *, dedupe: bool = True) -> tuple[DocumentRevision, bool]:
    """Snapshot head saat ini. Bila isinya sama dengan revisi terakhir, revisi itu yang dikembalikan."""
    # Kunci baris dokumen agar nomor revisi berurutan walau ada permintaan bersamaan (C12).
    db.execute(select(Document.id).where(Document.id == doc.id).with_for_update())
    latest = _latest_revision(db, doc)
    sha = _sha(doc.content_json)
    if dedupe and latest is not None and latest.content_sha256 == sha:
        return latest, False
    rev = DocumentRevision(document_id=doc.id, revision_no=(latest.revision_no + 1) if latest else 1,
                           head_version=doc.head_version, content_json=doc.content_json, content_sha256=sha,
                           reason=reason, created_by=user_id)
    db.add(rev)
    db.flush()
    # Sidik jari revisi masuk buku besar berantai (blockchain privat) di transaksi yang sama.
    ledger.append(db, "revision", sha, document_id=doc.id, subject_id=rev.id,
                  meta={"revision_no": rev.revision_no, "reason": str(reason)})
    return rev, True


def _periodic_revision(db: Session, doc: Document, user: User, settings: Settings) -> bool:
    latest = _latest_revision(db, doc)
    if latest is not None and latest.created_at > datetime.now(UTC) - timedelta(
            minutes=settings.revision_interval_minutes):
        return False
    return _create_revision(db, doc, RevisionReason.periodic, user.id)[1]


# --- revisi --------------------------------------------------------------------------------------

def create_manual_revision(db: Session, doc: Document, user: User) -> DocumentRevision:
    rev, _ = _create_revision(db, doc, RevisionReason.manual, user.id)
    return rev


def list_revisions(db: Session, doc: Document) -> list[DocumentRevision]:
    return list(db.scalars(select(DocumentRevision).where(DocumentRevision.document_id == doc.id)
                           .order_by(DocumentRevision.revision_no.desc())))


def get_revision(db: Session, doc: Document, revision_id: uuid.UUID) -> DocumentRevision:
    rev = db.get(DocumentRevision, revision_id)
    if rev is None or rev.document_id != doc.id:
        raise NotFound("Revisi tidak ditemukan.")
    return rev


def restore_revision(db: Session, doc: Document, rev: DocumentRevision, base_version: int,
                     user: User) -> Document:
    if doc.head_version != base_version:
        raise Conflict("Dokumen sudah diubah di tempat lain; muat ulang sebelum memulihkan.",
                       code="version_conflict", details={"head_version": doc.head_version})
    # Simpan keadaan sekarang agar pemulihan bisa dibatalkan.
    _create_revision(db, doc, RevisionReason.restore, user.id)
    content = _normalize(doc, rev.content_json)
    assets, refs = _known_ids(db, doc)
    report = validate_draft(content, pinned_snapshot(db, doc), asset_ids=assets, reference_ids=refs)
    if not report.ok:
        raise AppError("Revisi tidak dapat dipulihkan (aset atau referensi sudah dihapus).",
                       code="invalid_document", details=report.errors, status_code=422)
    now = datetime.now(UTC)
    doc.content_json, doc.head_version = content, doc.head_version + 1
    doc.title = (content["metadata"].get("title") or doc.title)[:500]
    doc.last_saved_at = doc.updated_at = now
    db.flush()
    _rebuild_citations(db, doc)
    record(db, action="document.revision_restored", entity_type="document", entity_id=doc.id, actor_id=user.id,
           revision_no=rev.revision_no)
    return doc


# --- validasi & hapus ----------------------------------------------------------------------------

def validation(db: Session, doc: Document) -> schemas.ValidationOut:
    assets, refs = _known_ids(db, doc)
    r = validate_complete(doc.content_json, pinned_snapshot(db, doc), asset_ids=assets, reference_ids=refs)
    return schemas.ValidationOut(ok=r.ok, errors=r.errors, warnings=r.warnings, issues=r.issues)


def delete_document(db: Session, doc: Document, user: User) -> None:
    doc.deleted_at = datetime.now(UTC)
    record(db, action="document.deleted", entity_type="document", entity_id=doc.id, actor_id=user.id)


# --- aset ----------------------------------------------------------------------------------------

_FORMATS = {"PNG": ("image/png", "png"), "JPEG": ("image/jpeg", "jpg")}


def _assets_in_use(doc: Document) -> set[str]:
    return {n["attrs"]["asset_id"] for s in doc.content_json["sections"]
            for n in iter_nodes(s["content"]["content"]) if n.get("type") == "figure"}


def asset_out(asset: DocumentAsset, f: StoredFile, in_use: set[str]) -> schemas.AssetOut:
    return schemas.AssetOut(id=asset.id, width_px=asset.width_px, height_px=asset.height_px, dpi=asset.dpi,
                            mime_type=f.mime_type, size_bytes=f.size_bytes, original_filename=f.original_filename,
                            created_at=asset.created_at, in_use=str(asset.id) in in_use)


def list_assets(db: Session, doc: Document) -> list[schemas.AssetOut]:
    used = _assets_in_use(doc)
    rows = db.execute(select(DocumentAsset, StoredFile).join(StoredFile, StoredFile.id == DocumentAsset.file_id)
                      .where(DocumentAsset.document_id == doc.id, DocumentAsset.deleted_at.is_(None))
                      .order_by(DocumentAsset.created_at))
    return [asset_out(a, f, used) for a, f in rows]


def sanitize_image(data: bytes, settings: Settings) -> tuple[bytes, str, str, int, int, int | None]:
    """Validasi & re-encode gambar: hanya PNG/JPEG, batas ukuran & piksel, metadata (EXIF dll.) dibuang."""
    if len(data) > settings.max_asset_bytes:
        raise AppError(f"Ukuran file melebihi {settings.max_asset_bytes // (1024 * 1024)} MB.", code="asset_too_large",
                       status_code=413)
    try:
        with Image.open(io.BytesIO(data)) as probe:
            fmt = probe.format
            probe.verify()
        if fmt not in _FORMATS:
            raise AppError("Hanya gambar PNG atau JPEG yang diizinkan.", code="unsupported_image", status_code=415)
        img = Image.open(io.BytesIO(data))
        if img.width * img.height > settings.max_asset_pixels:
            raise AppError("Resolusi gambar terlalu besar.", code="asset_too_large", status_code=413)
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise AppError("File bukan gambar PNG/JPEG yang valid.", code="unsupported_image", status_code=415) from e
    dpi_info = img.info.get("dpi")
    dpi = round(float(dpi_info[0])) if dpi_info and dpi_info[0] else None
    mime, ext = _FORMATS[fmt]
    out = io.BytesIO()
    save_kwargs: dict[str, Any] = {"dpi": (dpi, dpi)} if dpi else {}
    if fmt == "JPEG":
        img.convert("RGB").save(out, "JPEG", quality=95, **save_kwargs)
    else:
        img.save(out, "PNG", optimize=True, **save_kwargs)
    return out.getvalue(), mime, ext, img.width, img.height, dpi


def upload_asset(db: Session, doc: Document, data: bytes, filename: str | None, user: User, storage: Storage,
                 settings: Settings) -> schemas.AssetOut:
    clean, mime, ext, width, height, dpi = sanitize_image(data, settings)
    asset_id = uuid7()
    key = f"documents/{doc.id}/{asset_id}.{ext}"
    storage.put(key, clean, mime)
    f = StoredFile(bucket=storage.bucket, storage_key=key, purpose="document_asset", mime_type=mime,
                   size_bytes=len(clean), sha256=hashlib.sha256(clean).hexdigest(),
                   original_filename=(filename or "")[:255] or None, uploaded_by=user.id)
    db.add(f)
    db.flush()
    asset = DocumentAsset(id=asset_id, document_id=doc.id, file_id=f.id, width_px=width, height_px=height, dpi=dpi)
    db.add(asset)
    db.flush()
    record(db, action="document.asset_uploaded", entity_type="document", entity_id=doc.id, actor_id=user.id,
           asset_id=str(asset_id), bytes=len(clean))
    return asset_out(asset, f, set())


def get_asset(db: Session, doc: Document, asset_id: uuid.UUID) -> tuple[DocumentAsset, StoredFile]:
    asset = db.get(DocumentAsset, asset_id)
    if asset is None or asset.document_id != doc.id or asset.deleted_at is not None:
        raise NotFound("Aset tidak ditemukan.")
    f = db.get(StoredFile, asset.file_id)
    assert f is not None
    return asset, f


def delete_asset(db: Session, doc: Document, asset_id: uuid.UUID, user: User) -> None:
    asset, _ = get_asset(db, doc, asset_id)
    if str(asset.id) in _assets_in_use(doc):
        raise Conflict("Gambar masih dipakai di dokumen; hapus dulu dari isi dokumen.", code="asset_in_use")
    # Soft delete: revisi lama mungkin masih merujuk aset ini.
    asset.deleted_at = datetime.now(UTC)
    record(db, action="document.asset_deleted", entity_type="document", entity_id=doc.id, actor_id=user.id,
           asset_id=str(asset.id))




# --- pembaruan ke versi template terbaru -----------------------------------------------------------

def upgrade_target(db: Session, doc: Document) -> TemplateVersion | None:
    """Versi terbit terbaru dari template yang sama, bila lebih baru dari versi yang dipakai dokumen."""
    cur = db.get(TemplateVersion, doc.template_version_id)
    if cur is None:
        return None
    latest = db.scalar(select(TemplateVersion).where(TemplateVersion.template_id == cur.template_id,
                                                     TemplateVersion.status == VersionStatus.published)
                       .order_by(TemplateVersion.published_at.desc()).limit(1))
    if latest is None or latest.id == cur.id or latest.resolved_config_json is None:
        return None
    if cur.published_at and latest.published_at and latest.published_at <= cur.published_at:
        return None
    return latest


def upgrade_info(db: Session, doc: Document) -> dict[str, Any]:
    cur = db.get(TemplateVersion, doc.template_version_id)
    target = upgrade_target(db, doc)
    return {"available": target is not None, "current_version": cur.version if cur else None,
            "new_version": target.version if target else None}


def upgrade_template(db: Session, doc: Document, user: User, base_version: int) -> Document:
    """Pindahkan dokumen ke versi template terbaru. Isi tetap; format (aturan & halaman otomatis) mengikuti versi baru.
    Keadaan sebelumnya disimpan sebagai revisi sehingga bisa dipulihkan."""
    if doc.head_version != base_version:
        raise Conflict("Dokumen sudah diubah di tempat lain; muat ulang dulu.", code="version_conflict",
                       details={"head_version": doc.head_version})
    target = upgrade_target(db, doc)
    if target is None:
        raise AppError("Tidak ada versi template yang lebih baru.", code="no_upgrade", status_code=409)
    snapshot = target.resolved_config_json
    editable = {s["key"] for s in snapshot["structure"] if s["kind"] == "editable"}
    missing = sorted({s["section_key"] for s in doc.content_json["sections"]} - editable)
    if missing:
        raise AppError("Versi baru tidak memuat semua bagian dokumen ini; hubungi admin template.",
                       code="upgrade_incompatible", details=missing, status_code=422)
    content = {**doc.content_json, "template_version_id": str(target.id)}
    assets, refs = _known_ids(db, doc)
    report = validate_draft(content, snapshot, asset_ids=assets, reference_ids=refs)
    if not report.ok:
        raise AppError("Dokumen tidak valid untuk versi baru.", code="upgrade_invalid", details=report.errors,
                       status_code=422)
    _create_revision(db, doc, RevisionReason.migration, user.id, dedupe=False)   # titik pulih versi template lama
    old = doc.template_version_id
    now = datetime.now(UTC)
    doc.template_version_id = target.id
    doc.content_json, doc.head_version = content, doc.head_version + 1
    doc.last_saved_at = doc.updated_at = now
    db.flush()
    record(db, action="document.template_upgraded", entity_type="document", entity_id=doc.id, actor_id=user.id,
           from_version=str(old), to_version=str(target.id))
    return doc
