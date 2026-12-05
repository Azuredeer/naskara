"""Impor dokumen peraturan → ekstraksi otomatis (Claude) → pedoman + aturan + isu + template draf.

Template TIDAK pernah langsung terbit: hasilnya draf dengan aturan berstatus `extracted`/`unknown` yang harus
diverifikasi peninjau prodi (alur M3) sebelum dapat diterbitkan.
"""

import hashlib
import logging
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import AppRole, GuidelineStatus, IssueStatus, JobStatus, SourceKind
from app.core.errors import AppError, Conflict, NotFound
from app.core.ids import uuid7
from app.core.storage import Storage
from app.modules.access import service as access
from app.modules.audit.service import record
from app.modules.extraction import builder, claude
from app.modules.extraction.models import ExtractionRun, GuidelineSource
from app.modules.extraction.sources import SourceDoc, SourceError, load
from app.modules.files.models import StoredFile
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.org.models import Faculty, StudyProgram, University
from app.modules.templates.models import Template, TemplateVersion
from app.modules.templates.schemas import ImportIn
from app.modules.templates.service import import_snapshot

log = logging.getLogger("usk.extraction")
EDITORS = {AppRole.template_admin}
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
MAX_FILES = 6
MAX_PDF_BYTES_TOTAL = 22 * 1024 * 1024   # base64 ±1,33× → di bawah batas 32 MB per permintaan Claude API
MAX_PAGES_TOTAL = 600                    # batas halaman PDF per permintaan Claude API
DOCUMENT_TYPES = ("undergraduate_thesis", "undergraduate_thesis_proposal", "masters_thesis")


@dataclass
class Upload:
    filename: str
    kind: SourceKind
    data: bytes


def _mime(u: Upload) -> str:
    if u.data[:5] == b"%PDF-":
        return "application/pdf"
    if u.data[:2] == b"PK" and u.filename.lower().endswith(".docx"):
        return DOCX_MIME
    raise AppError(f"{u.filename}: hanya PDF atau Word (.docx) yang didukung.", code="unsupported_file",
                   status_code=422)


def _scope_code(db: Session, scope: access.Scope) -> str:
    if scope.type.value == "study_program":
        sp = db.get(StudyProgram, scope.id)
        fac = db.get(Faculty, sp.faculty_id) if sp else None
        uni = db.get(University, fac.university_id) if fac else None
        parts = [uni and uni.code, fac and fac.code, sp and sp.code]
    elif scope.type.value == "faculty":
        fac = db.get(Faculty, scope.id)
        uni = db.get(University, fac.university_id) if fac else None
        parts = [uni and uni.code, fac and fac.code]
    else:
        uni = db.get(University, scope.id)
        parts = [uni and uni.code]
    return re.sub(r"[^A-Z0-9-]+", "-", "-".join(p for p in parts if p).upper()).strip("-") or "PEDOMAN"


def enabled(settings: Settings) -> bool:
    return bool(settings.anthropic_api_key) and settings.extraction_enabled


def create_import(db: Session, storage: Storage, settings: Settings, *, actor_id: uuid.UUID, scope: access.Scope,
                  title: str, document_type: str, variant: str | None, uploads: list[Upload]
                  ) -> tuple[Guideline, ExtractionRun]:
    if not enabled(settings):
        raise AppError("Ekstraksi otomatis belum diaktifkan di server ini (ANTHROPIC_API_KEY belum diisi).",
                       code="extraction_disabled", status_code=503)
    if scope.type.value == "global":
        raise AppError("Pilih universitas, fakultas, atau program studi.", code="invalid_scope", status_code=422)
    access.validate_scope(db, scope)
    access.require_scope_role(db, actor_id, EDITORS, scope, "mengunggah peraturan")
    if document_type not in DOCUMENT_TYPES:
        raise AppError("Jenis dokumen tidak dikenal.", code="invalid_document_type", status_code=422)
    if not 1 <= len(uploads) <= MAX_FILES:
        raise AppError(f"Unggah 1–{MAX_FILES} berkas.", code="invalid_files", status_code=422)
    if not any(u.kind == SourceKind.guideline_pdf for u in uploads) and not any(
            u.kind == SourceKind.template_docx for u in uploads):
        raise AppError("Sertakan minimal satu panduan/peraturan (PDF) atau template Word.", code="invalid_files",
                       status_code=422)

    # Baca sekarang agar berkas rusak/terkunci ditolak sebelum ada biaya.
    docs: list[SourceDoc] = []
    for i, u in enumerate(uploads):
        mime = _mime(u)
        if (mime == DOCX_MIME) != (u.kind == SourceKind.template_docx):
            raise AppError(f"{u.filename}: jenis berkas tidak sesuai pilihan ({u.kind.value}).", code="invalid_files",
                           status_code=422)
        try:
            docs.append(load(i, u.filename, u.kind.value, mime, u.data))
        except SourceError as e:
            raise AppError(f"{u.filename}: {e}", code="unreadable_file", status_code=422) from e
    pdf_bytes = sum(len(u.data) for u, d in zip(uploads, docs, strict=True) if d.mime_type == "application/pdf")
    if pdf_bytes > MAX_PDF_BYTES_TOTAL:
        raise AppError("Total ukuran PDF melebihi 22 MB. Kompres PDF atau unggah hanya bagian yang memuat aturan "
                       "format.", code="files_too_large", status_code=422)
    pages = sum(d.page_count for d in docs if d.mime_type == "application/pdf")
    if pages > MAX_PAGES_TOTAL:
        raise AppError(f"Total {pages} halaman PDF melebihi batas {MAX_PAGES_TOTAL}.", code="too_many_pages",
                       status_code=422)

    code = f"{_scope_code(db, scope)}-{datetime.now(UTC):%Y%m%d}-{uuid7().hex[-4:].upper()}"
    g = Guideline(scope_type=scope.type, scope_id=scope.id, code=code, title=title.strip()[:300],
                  status=GuidelineStatus.draft, uploaded_by=actor_id,
                  notes="Dibuat dari unggahan dokumen resmi; aturan diekstrak otomatis dan wajib diverifikasi.")
    db.add(g)
    db.flush()
    first_guideline_file = None
    for u, d in zip(uploads, docs, strict=True):
        key = f"guidelines/{code}/{d.index}-{uuid7()}.{'pdf' if d.mime_type == 'application/pdf' else 'docx'}"
        storage.put(key, u.data, d.mime_type)
        f = StoredFile(bucket=storage.bucket, storage_key=key, purpose="guideline", mime_type=d.mime_type,
                       size_bytes=len(u.data), sha256=hashlib.sha256(u.data).hexdigest(),
                       original_filename=u.filename[:255], uploaded_by=actor_id)
        db.add(f)
        db.flush()
        db.add(GuidelineSource(guideline_id=g.id, position=d.index, kind=u.kind, file_id=f.id,
                               page_count=d.page_count, scanned_pages=len(d.scanned_pages)))
        if first_guideline_file is None and u.kind == SourceKind.guideline_pdf:
            first_guideline_file, g.page_count = f.id, d.page_count
    g.file_id = first_guideline_file
    run = ExtractionRun(guideline_id=g.id, document_type=document_type, variant=(variant or "").strip() or None,
                        requested_by=actor_id, summary={})
    db.add(run)
    db.flush()
    record(db, action="guideline.import_requested", entity_type="guideline", entity_id=g.id, actor_id=actor_id,
           files=len(uploads), pages=pages, document_type=document_type)
    return g, run


def get_run(db: Session, run_id: uuid.UUID, actor_id: uuid.UUID) -> tuple[ExtractionRun, Guideline]:
    run = db.get(ExtractionRun, run_id)
    g = db.get(Guideline, run.guideline_id) if run else None
    if run is None or g is None or not access.has_role(db, actor_id, EDITORS | {AppRole.template_approver},
                                                         access.Scope(g.scope_type, g.scope_id)):
        raise NotFound("Ekstraksi tidak ditemukan.")
    return run, g


def retry(db: Session, run: ExtractionRun, actor_id: uuid.UUID) -> ExtractionRun:
    if run.status != JobStatus.failed:
        raise Conflict("Hanya ekstraksi yang gagal yang dapat diulang.", code="not_failed")
    if db.scalar(select(func.count()).select_from(GuidelineRule).where(GuidelineRule.guideline_id == run.guideline_id)):
        raise Conflict("Pedoman ini sudah memiliki aturan; buat impor baru.", code="already_extracted")
    new = ExtractionRun(guideline_id=run.guideline_id, document_type=run.document_type, variant=run.variant,
                        requested_by=actor_id, summary={})
    db.add(new)
    db.flush()
    return new


# --- menjalankan ekstraksi (worker `extractor` / tugas latar / inline untuk test) ---------------

def _fail(run: ExtractionRun, code: str, message: str) -> None:
    run.status, run.error_code, run.error_message = JobStatus.failed, code, message[:1000]
    run.finished_at = datetime.now(UTC)


def run_extraction(db: Session, run_id: uuid.UUID, storage: Storage, settings: Settings,
                   client_factory: claude.ClientFactory | None = None) -> ExtractionRun:
    run = db.get(ExtractionRun, run_id)
    if run is None:
        raise NotFound("Ekstraksi tidak ditemukan.")
    if run.status != JobStatus.queued:
        return run
    g = db.get(Guideline, run.guideline_id)
    assert g is not None
    run.status, run.started_at, run.model = JobStatus.running, datetime.now(UTC), claude.MODEL
    db.commit()  # status "running" terlihat selama panggilan Claude (bisa beberapa menit), tanpa transaksi terbuka

    rows = db.execute(select(GuidelineSource, StoredFile).join(StoredFile, StoredFile.id == GuidelineSource.file_id)
                      .where(GuidelineSource.guideline_id == g.id).order_by(GuidelineSource.position)).all()
    try:
        files = [storage.get(f.storage_key) for _, f in rows]
        docs = [load(s.position, f.original_filename or f.storage_key, s.kind.value, f.mime_type, data)
                for (s, f), data in zip(rows, files, strict=True)]
        names = access.scope_names(db, access.Scope(g.scope_type, g.scope_id))
        scope_label = " · ".join(n for n in (names["university"], names["faculty"], names["study_program"]) if n)
        prompt = claude.instructions(scope_label=scope_label, document_type=builder.DOC_TYPE_LABEL[run.document_type],
                                     variant=run.variant, sources=docs)
        client = client_factory() if client_factory else claude.client_for(settings.anthropic_api_key)
        result, usage = claude.call_claude(client, docs, files, prompt)
    except claude.ExtractionFailed as e:
        _fail(run, e.code, e.message)
        db.commit()
        return run
    except SourceError as e:
        _fail(run, "SOURCE_UNREADABLE", str(e))
        db.commit()
        return run
    except Exception:  # noqa: BLE001 - jangan biarkan job menggantung berstatus running
        log.exception("ekstraksi %s gagal", run.id)
        _fail(run, "INTERNAL", "Terjadi kesalahan saat ekstraksi. Coba lagi atau hubungi admin.")
        db.commit()
        return run

    run.request_id = usage["request_id"]
    run.input_tokens, run.output_tokens = usage["input_tokens"], usage["output_tokens"]
    run.cost_usd, run.model = usage["cost_usd"], usage["model"]
    built = builder.build(result, docs)
    file_ids = {s.position: s.file_id for s, _ in rows}
    codes = _persist(db, g, built, file_ids, result)
    run.template_version_id = _create_template(db, g, run, built, names, codes)
    run.summary = {**built.summary, "document_title": result.document.title}
    run.status, run.finished_at = JobStatus.succeeded, datetime.now(UTC)
    record(db, action="guideline.extracted", entity_type="guideline", entity_id=g.id, actor_id=run.requested_by,
           run_id=str(run.id), cost_usd=float(run.cost_usd or 0), **{k: v for k, v in built.summary.items()
                                                                     if isinstance(v, int)})
    db.commit()
    return run


def _persist(db: Session, g: Guideline, built: builder.Built, file_ids: dict[int, uuid.UUID],
             result: claude.ExtractionResult) -> dict[str, str]:
    doc = result.document
    if doc.issuer and not g.issuer:
        g.issuer = doc.issuer[:300]
    if doc.document_number and not g.document_number:
        g.document_number = doc.document_number[:200]
    if doc.issued_on and re.fullmatch(r"\d{4}-\d{2}-\d{2}", doc.issued_on) and not g.issued_on:
        try:
            g.issued_on = datetime.fromisoformat(doc.issued_on).date()
        except ValueError:
            pass
    codes: dict[str, str] = {}
    for n, r in enumerate(built.rules, start=1):
        code = f"{g.code}-R{n:03d}"
        codes[r.rule_key] = code
        db.add(GuidelineRule(guideline_id=g.id, code=code, rule_key=r.rule_key, candidate_value=r.value,
                             source_page=r.page if r.page and r.page >= 1 else None, source_quote=r.quote,
                             extraction_method=r.method, confidence=r.confidence, status=r.status, note=r.note,
                             source_file_id=file_ids.get(r.source_index) if r.source_index is not None else None,
                             quote_check=r.quote_check))
    for i in built.issues:
        db.add(GuidelineIssue(guideline_id=g.id, code=i.code, description=i.description, pages=i.pages,
                              location=i.location, proposed_resolution=i.proposed_resolution, status=i.status))
    db.flush()
    return codes


def _next_version(db: Session, code: str) -> str:
    t = db.scalar(select(Template).where(Template.code == code))
    if t is None:
        return "0.1.0"
    versions = db.scalars(select(TemplateVersion.version).where(TemplateVersion.template_id == t.id)).all()
    minor = max((int(v.split(".")[1]) for v in versions if v.startswith("0.")), default=0)
    return f"0.{minor + 1}.0"


def _create_template(db: Session, g: Guideline, run: ExtractionRun, built: builder.Built,
                     names: dict[str, str | None], codes: dict[str, str]) -> uuid.UUID | None:
    if not built.structure:
        return None
    code = builder.template_code(g.code, run.document_type)
    snap = builder.snapshot(
        built=built, rule_codes=codes, code=code,
        name=f"{builder.DOC_TYPE_LABEL[run.document_type]} — {g.title} (draf otomatis)",
        document_type=run.document_type, variant=run.variant, version=_next_version(db, code), names=names,
        guideline={"id": g.code, "title": g.title, "issued": g.issued_on.isoformat() if g.issued_on else None,
                   "scope": g.scope_type.value})
    errors = builder.snapshot_errors(snap)
    if errors:
        db.add(GuidelineIssue(guideline_id=g.id, code="TPL", description="Template draf tidak dapat dibuat otomatis: "
                              + "; ".join(errors[:5]), status=IssueStatus.open))
        built.summary["template_error"] = errors[:5]
        return None
    _, v = import_snapshot(db, ImportIn(scope_type=g.scope_type, scope_id=g.scope_id, snapshot=snap), actor_id=None)
    return v.id


def run_out(run: ExtractionRun, g: Guideline) -> dict[str, Any]:
    return {"id": run.id, "guideline_id": g.id, "guideline_code": g.code, "guideline_title": g.title,
            "status": run.status, "document_type": run.document_type, "variant": run.variant, "model": run.model,
            "input_tokens": run.input_tokens, "output_tokens": run.output_tokens,
            "cost_usd": float(run.cost_usd) if run.cost_usd is not None else None, "summary": run.summary or {},
            "template_version_id": run.template_version_id, "error_code": run.error_code,
            "error_message": run.error_message, "requested_at": run.requested_at, "started_at": run.started_at,
            "finished_at": run.finished_at}
