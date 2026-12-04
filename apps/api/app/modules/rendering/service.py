"""Pipeline render (desain §6): permintaan -> revisi beku -> job -> worker -> PDF di storage.

Render selalu merujuk revisi (bukan head) sehingga hasilnya dapat direproduksi, dan memakai cache bila
isi revisi, snapshot template, referensi, aset, layout pack, dan versi renderer sama persis.
"""

import hashlib
import json
import os
import socket
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from uskcore.canonical import canonical_json
from uskcore.document import iter_nodes, validate_complete
from uskcore.paths import schema_dir

from app.core.config import Settings
from app.core.enums import JobStatus, RenderKind, RevisionReason
from app.core.errors import AppError, NotFound
from app.core.storage import Storage
from app.modules.access.service import Scope, ancestors
from app.modules.audit.service import record
from app.modules.auth.models import User
from app.modules.documents import service as docs
from app.modules.documents.models import BibReference, Document, DocumentAsset, DocumentRevision
from app.modules.files.models import StoredFile
from app.modules.guidelines.models import InstitutionAsset
from app.modules.rendering.models import RenderJob, RenderOutput
from app.modules.templates.models import Template, TemplateVersion

_EXT = {"image/png": "png", "image/jpeg": "jpg"}


def renderer_version() -> str:
    from uskrender import RENDERER_VERSION

    return os.environ.get("RENDERER_IMAGE_TAG") or f"uskrender-{RENDERER_VERSION}"


# --- data masukan ---------------------------------------------------------------------------------

def reference_dict(r: BibReference) -> dict[str, Any]:
    """Baris bib_references -> bentuk reference.schema.json (dipakai generator .bib)."""
    d: dict[str, Any] = {"id": str(r.id), "type": r.type.value, "title": r.title, "authors": r.authors, "year": r.year}
    if r.container_title:
        d["booktitle" if r.type.value == "inproceedings" else "journal"] = r.container_title
    if r.publisher:
        d["institution" if r.type.value in ("report", "thesis") else "publisher"] = r.publisher
    for f in ("volume", "issue", "pages", "doi", "url"):
        if getattr(r, f):
            d[f] = getattr(r, f)
    if r.accessed_on:
        d["urldate"] = r.accessed_on.isoformat()
    return d


def _reference_errors(refs: list[dict]) -> list[str]:
    schema = json.loads((schema_dir() / "reference.schema.json").read_text(encoding="utf-8"))
    return [f"referensi: {'/'.join(map(str, e.absolute_path))}: {e.message[:200]}"
            for e in Draft202012Validator(schema).iter_errors(refs)]


def _cited_reference_ids(content: dict) -> set[str]:
    return {rid for s in content["sections"] for n in iter_nodes(s["content"]["content"])
            if n.get("type") == "citation" for rid in n["attrs"]["reference_ids"]}


def _figure_asset_ids(content: dict) -> set[str]:
    return {n["attrs"]["asset_id"] for s in content["sections"] for n in iter_nodes(s["content"]["content"])
            if n.get("type") == "figure"}


def _logo_keys(snapshot: dict) -> set[str]:
    return {s["params"]["logo_asset"] for s in snapshot["structure"] if (s.get("params") or {}).get("logo_asset")}


def institution_asset(db: Session, template: Template, key: str) -> tuple[InstitutionAsset, StoredFile] | None:
    """Aset institusi (mis. logo) dari scope template atau scope di atasnya; yang paling spesifik menang."""
    chain = ancestors(db, Scope(template.scope_type, template.scope_id))
    rank = {"study_program": 0, "faculty": 1, "university": 2, "global": 3}
    rows = db.execute(select(InstitutionAsset, StoredFile).join(StoredFile, StoredFile.id == InstitutionAsset.file_id)
                      .where(InstitutionAsset.asset_key == key)).all()
    candidates = [(a, f) for a, f in rows if Scope(a.scope_type, a.scope_id) in chain]
    return min(candidates, key=lambda af: rank[af[0].scope_type.value]) if candidates else None


def _inputs(db: Session, doc: Document, content: dict, version: TemplateVersion, template: Template):
    snapshot = version.resolved_config_json
    assert snapshot is not None
    cited = _cited_reference_ids(content)
    refs = [reference_dict(r) for r in db.scalars(select(BibReference).where(
        BibReference.owner_id == doc.owner_id, BibReference.deleted_at.is_(None)))]
    figure_ids = _figure_asset_ids(content)
    assets = {str(a.id): f for a, f in db.execute(
        select(DocumentAsset, StoredFile).join(StoredFile, StoredFile.id == DocumentAsset.file_id)
        .where(DocumentAsset.document_id == doc.id))
        if str(a.id) in figure_ids}
    logos = {}
    for key in _logo_keys(snapshot):
        found = institution_asset(db, template, key)
        if found:
            logos[key] = found[1]
    return snapshot, refs, cited, assets, logos


def cache_key(revision: DocumentRevision, version: TemplateVersion, refs: list[dict], cited: set[str],
              assets: dict[str, StoredFile], logos: dict[str, StoredFile]) -> str:
    parts = {
        "revision": revision.content_sha256,
        "template": version.content_hash,
        "layout_pack": [version.layout_pack_name, version.layout_pack_version],
        "renderer": renderer_version(),
        "references": [r for r in refs if r["id"] in cited],
        "assets": {k: f.sha256 for k, f in sorted(assets.items())},
        "logos": {k: f.sha256 for k, f in sorted(logos.items())},
    }
    return hashlib.sha256(canonical_json(parts).encode("utf-8")).hexdigest()


# --- permintaan -----------------------------------------------------------------------------------

def request_render(db: Session, doc: Document, user: User, kind: RenderKind) -> tuple[RenderJob, bool]:
    """Buat job render (atau kembalikan hasil cache). Mengembalikan (job, perlu_dikerjakan)."""
    assets_ids, ref_ids = docs._known_ids(db, doc)  # noqa: SLF001
    version = db.get(TemplateVersion, doc.template_version_id)
    template = db.get(Template, version.template_id) if version else None
    assert version is not None and template is not None and version.resolved_config_json is not None
    report = validate_complete(doc.content_json, version.resolved_config_json, asset_ids=assets_ids,
                               reference_ids=ref_ids)
    if not report.ok:
        raise AppError("Dokumen belum lengkap untuk dirender. Lihat panel Kelengkapan.", code="document_incomplete",
                       details=report.errors, status_code=422)

    revision, _ = docs._create_revision(db, doc, RevisionReason.render, user.id)  # noqa: SLF001
    _, refs, cited, assets, logos = _inputs(db, doc, revision.content_json, version, template)
    key = cache_key(revision, version, refs, cited, assets, logos)

    now = datetime.now(UTC)
    cached = db.execute(
        select(RenderOutput, RenderJob).join(RenderJob, RenderJob.id == RenderOutput.render_job_id)
        .where(RenderOutput.cache_key == key, RenderJob.document_id == doc.id,
               or_(RenderOutput.expires_at.is_(None), RenderOutput.expires_at > now))
        .order_by(RenderOutput.created_at.desc()).limit(1)).first()
    if cached:
        output, job = cached
        if kind == RenderKind.export and output.expires_at is not None:
            output.expires_at = None  # ekspor menyimpan hasil secara permanen
        record(db, action="render.cache_hit", entity_type="document", entity_id=doc.id, actor_id=user.id,
               job_id=str(job.id), kind=kind.value)
        return job, False

    job = RenderJob(document_id=doc.id, revision_id=revision.id, template_version_id=version.id, kind=kind,
                    status=JobStatus.queued, cache_key=key, requested_by=user.id)
    db.add(job)
    db.flush()
    record(db, action="render.requested", entity_type="document", entity_id=doc.id, actor_id=user.id,
           job_id=str(job.id), kind=kind.value)
    return job, True


# --- eksekusi (worker) ----------------------------------------------------------------------------

def _store(db: Session, storage: Storage, key: str, data: bytes, mime: str, purpose: str,
           name: str | None) -> StoredFile:
    storage.put(key, data, mime)
    f = StoredFile(bucket=storage.bucket, storage_key=key, purpose=purpose, mime_type=mime, size_bytes=len(data),
                   sha256=hashlib.sha256(data).hexdigest(), original_filename=name)
    db.add(f)
    db.flush()
    return f


def _fail(job: RenderJob, code: str, message: str, node_id: str | None = None) -> None:
    job.status, job.error_code, job.error_message = JobStatus.failed, code, message[:2000]
    job.error_node_id = node_id
    job.finished_at = datetime.now(UTC)


def run_render(db: Session, job_id: uuid.UUID, storage: Storage, settings: Settings) -> RenderJob:
    from uskrender.compiler import RenderError, compile_pdf
    from uskrender.generator import ValidationFailed, generate

    job = db.get(RenderJob, job_id)
    if job is None:
        raise NotFound("Job render tidak ditemukan.")
    if job.status not in (JobStatus.queued, JobStatus.failed):
        return job
    job.status, job.started_at, job.attempt = JobStatus.running, datetime.now(UTC), job.attempt + 1
    job.worker_id = socket.gethostname()[:100]
    db.flush()

    doc = db.get(Document, job.document_id)
    revision = db.get(DocumentRevision, job.revision_id)
    version = db.get(TemplateVersion, job.template_version_id)
    template = db.get(Template, version.template_id) if version else None
    assert doc and revision and version and template
    snapshot, refs, cited, assets, logos = _inputs(db, doc, revision.content_json, version, template)
    used_refs = [r for r in refs if r["id"] in cited]
    ref_errors = _reference_errors(used_refs)
    if ref_errors:
        _fail(job, "REFERENCE_INVALID", "; ".join(ref_errors[:5]))
        return job

    with tempfile.TemporaryDirectory(prefix="usk-render-") as tmp:
        asset_dir = Path(tmp) / "assets"
        asset_dir.mkdir()
        for name, f in [*assets.items(), *logos.items()]:
            (asset_dir / f"{name}.{_EXT.get(f.mime_type, 'png')}").write_bytes(storage.get(f.storage_key))
        try:
            src = generate(revision.content_json, snapshot, used_refs, asset_dir)
            result = compile_pdf(src, Path(tmp) / "out.pdf", step_timeout=settings.render_step_timeout_s,
                                 total_timeout=settings.render_total_timeout_s, max_pages=settings.render_max_pages)
        except ValidationFailed as e:
            _fail(job, "CONTENT_INVALID", "; ".join(e.errors[:5]))
            return job
        except RenderError as e:
            if e.internal_log:
                _store(db, storage, f"renders/{job.id}/compile.log", e.internal_log.encode("utf-8", "replace"),
                       "text/plain", "render_log", None)
            _fail(job, e.code, e.user_message, e.node_id)
            return job
        except Exception:  # noqa: BLE001 - error tak terduga (mis. compiler tidak ada) tidak boleh menjatuhkan request
            import logging

            logging.getLogger("usk.render").exception("render job %s gagal", job.id)
            _fail(job, "INTERNAL", "Terjadi kesalahan pada server render. Coba lagi nanti atau hubungi admin.")
            return job
        pdf = result.pdf_path.read_bytes()
        log_path = result.pdf_path.with_suffix(".log")
        pdf_file = _store(db, storage, f"renders/{job.id}/document.pdf", pdf, "application/pdf", "render_pdf",
                          f"{doc.title[:80]}.pdf")
        log_file = (_store(db, storage, f"renders/{job.id}/compile.log", log_path.read_bytes(), "text/plain",
                           "render_log", None) if log_path.is_file() else None)
        expires = (datetime.now(UTC) + timedelta(hours=settings.preview_retention_hours)
                   if job.kind == RenderKind.preview else None)
        db.add(RenderOutput(render_job_id=job.id, pdf_file_id=pdf_file.id,
                            log_file_id=log_file.id if log_file else None,
                            cache_key=job.cache_key, page_count=result.page_count, renderer_version=renderer_version(),
                            engine=result.engine, expires_at=expires))
    job.status, job.finished_at = JobStatus.succeeded, datetime.now(UTC)
    job.error_code = job.error_message = job.error_node_id = None
    db.flush()
    return job


# --- tampilan -------------------------------------------------------------------------------------

def get_owned_job(db: Session, job_id: uuid.UUID, user: User) -> tuple[RenderJob, Document]:
    job = db.get(RenderJob, job_id)
    doc = db.get(Document, job.document_id) if job else None
    if job is None or doc is None or doc.owner_id != user.id or doc.deleted_at is not None:
        raise NotFound("Job render tidak ditemukan.")
    return job, doc


def output_of(db: Session, job: RenderJob) -> RenderOutput | None:
    return db.scalar(select(RenderOutput).where(RenderOutput.render_job_id == job.id))


def job_out(db: Session, job: RenderJob) -> dict[str, Any]:
    out = output_of(db, job)
    rev = db.get(DocumentRevision, job.revision_id)
    return {"id": job.id, "document_id": job.document_id, "kind": job.kind, "status": job.status,
            "revision_no": rev.revision_no if rev else None, "error_code": job.error_code,
            "error_message": job.error_message, "error_node_id": job.error_node_id, "requested_at": job.requested_at,
            "started_at": job.started_at, "finished_at": job.finished_at,
            "page_count": out.page_count if out else None,
            "expires_at": out.expires_at if out else None,
            "pdf_available": bool(out and (out.expires_at is None or out.expires_at > datetime.now(UTC)))}


def list_jobs(db: Session, doc: Document, limit: int = 20) -> list[RenderJob]:
    return list(db.scalars(select(RenderJob).where(RenderJob.document_id == doc.id)
                           .order_by(RenderJob.requested_at.desc(), RenderJob.id.desc()).limit(limit)))


def pdf_file(db: Session, job: RenderJob) -> StoredFile:
    out = output_of(db, job)
    if out is None or (out.expires_at is not None and out.expires_at <= datetime.now(UTC)):
        raise NotFound("PDF tidak tersedia (belum selesai atau sudah kedaluwarsa).")
    f = db.get(StoredFile, out.pdf_file_id)
    assert f is not None
    return f
