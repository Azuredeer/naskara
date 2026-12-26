"""Pipeline render (desain §6): permintaan -> revisi beku -> job -> worker -> PDF di storage.

Render selalu merujuk revisi (bukan head) sehingga hasilnya dapat direproduksi, dan memakai cache bila
isi revisi, snapshot template, referensi, aset, layout pack, dan versi renderer sama persis.
"""

import hashlib
import io
import logging
import os
import re
import socket
import tempfile
import uuid
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session
from uskcore.canonical import canonical_json
from uskcore.document import iter_nodes, validate_complete, validate_draft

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
from app.modules.ledger import service as ledger
from app.modules.references.service import reference_dict, reference_errors
from app.modules.rendering.models import RenderJob, RenderOutput
from app.modules.templates.models import Template, TemplateVersion

_EXT = {"image/png": "png", "image/jpeg": "jpg"}


def renderer_version() -> str:
    from uskrender import RENDERER_VERSION

    return os.environ.get("RENDERER_IMAGE_TAG") or f"uskrender-{RENDERER_VERSION}"


# --- data masukan ---------------------------------------------------------------------------------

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
              assets: dict[str, StoredFile], logos: dict[str, StoredFile], draft: bool = False) -> str:
    parts: dict = {
        "revision": revision.content_sha256,
        "template": version.content_hash,
        "layout_pack": [version.layout_pack_name, version.layout_pack_version],
        "renderer": renderer_version(),
        "references": [r for r in refs if r["id"] in cited],
        "assets": {k: f.sha256 for k, f in sorted(assets.items())},
        "logos": {k: f.sha256 for k, f in sorted(logos.items())},
    }
    if draft:
        parts["draft"] = True   # hanya ditambahkan untuk draf agar kunci cache render final lama tetap sama
    return hashlib.sha256(canonical_json(parts).encode("utf-8")).hexdigest()


# --- permintaan -----------------------------------------------------------------------------------

def request_render(db: Session, doc: Document, user: User, kind: RenderKind,
                   prefetch: bool = False) -> tuple[RenderJob, bool]:
    """Buat job render (atau kembalikan hasil cache). Mengembalikan (job, perlu_dikerjakan).

    `prefetch`: persiapan otomatis di latar — dilewati bila dokumen ini sedang dirender (tidak menambah beban)."""
    if prefetch:
        busy = db.scalar(select(RenderJob).where(RenderJob.document_id == doc.id,
                                                 RenderJob.status.in_((JobStatus.queued, JobStatus.running)))
                         .order_by(RenderJob.requested_at.desc()).limit(1))
        if busy is not None:
            return busy, False
    assets_ids, ref_ids = docs._known_ids(db, doc)  # noqa: SLF001
    version = db.get(TemplateVersion, doc.template_version_id)
    template = db.get(Template, version.template_id) if version else None
    assert version is not None and template is not None and version.resolved_config_json is not None
    draft = kind == RenderKind.draft
    # Draf hanya butuh isi yang aman dicetak (aset/sitasi ada, persamaan valid); final harus lengkap.
    check = validate_draft if draft else validate_complete
    report = check(doc.content_json, version.resolved_config_json, asset_ids=assets_ids, reference_ids=ref_ids)
    if not report.ok:
        if draft:
            raise AppError("Ada isi yang belum bisa dicetak. Perbaiki dulu item berikut.", code="document_invalid",
                           details=report.errors, status_code=422)
        raise AppError("Dokumen belum lengkap untuk dirender. Lihat panel Kelengkapan.", code="document_incomplete",
                       details=report.errors, status_code=422)

    revision, _ = docs._create_revision(db, doc, RevisionReason.render, user.id)  # noqa: SLF001
    _, refs, cited, assets, logos = _inputs(db, doc, revision.content_json, version, template)
    key = cache_key(revision, version, refs, cited, assets, logos, draft=draft)

    now = datetime.now(UTC)
    cached = db.execute(
        select(RenderOutput, RenderJob).join(RenderJob, RenderJob.id == RenderOutput.render_job_id)
        .where(RenderOutput.cache_key == key, RenderJob.document_id == doc.id,
               RenderOutput.parts.is_not(None),   # hasil lama tanpa peta halaman bagian dibuat ulang sekali
               or_(RenderOutput.expires_at.is_(None), RenderOutput.expires_at > now))
        .order_by(RenderOutput.created_at.desc()).limit(1)).first()
    if cached:
        output, job = cached
        if kind == RenderKind.export and output.expires_at is not None:
            output.expires_at = None  # ekspor menyimpan hasil secara permanen
        record(db, action="render.cache_hit", entity_type="document", entity_id=doc.id, actor_id=user.id,
               job_id=str(job.id), kind=kind.value)
        return job, False

    # Render dengan isi sama sedang berjalan (mis. disiapkan di latar belakang): ikut menunggu job itu.
    running = db.scalar(select(RenderJob).where(
        RenderJob.document_id == doc.id, RenderJob.cache_key == key,
        RenderJob.status.in_((JobStatus.queued, JobStatus.running))).order_by(RenderJob.requested_at.desc()).limit(1))
    if running is not None:
        return running, False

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


# --- warm start: berkas bantu LaTeX dari render terakhir dokumen (daftar isi, nomor halaman, daftar pustaka) ----
# Disimpan langsung di storage (cache, tanpa baris stored_files); hilang/rusak → render dari nol, tetap benar.

def _warm_key(document_id: uuid.UUID, version_id: uuid.UUID) -> str:
    return f"render-warm/{document_id}/{version_id}.zip"


def _load_warm(storage: Storage, document_id: uuid.UUID, version_id: uuid.UUID) -> dict[str, bytes] | None:
    try:
        with zipfile.ZipFile(io.BytesIO(storage.get(_warm_key(document_id, version_id)))) as z:
            return {n: z.read(n) for n in z.namelist() if "/" not in n}
    except Exception:  # noqa: BLE001 - cache opsional
        return None


def drop_warm(storage: Storage, document_id: uuid.UUID, version_id: uuid.UUID) -> None:
    """Buang cache berkas bantu (berisi potongan teks dokumen) — dipanggil saat dokumen dihapus."""
    try:
        storage.delete(_warm_key(document_id, version_id))
    except Exception:  # noqa: BLE001 - tidak ada cache bukan kesalahan
        return


def _save_warm(storage: Storage, document_id: uuid.UUID, version_id: uuid.UUID, files: dict[str, bytes]) -> None:
    if not files:
        return
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            z.writestr(name, data)
    try:
        storage.put(_warm_key(document_id, version_id), buf.getvalue(), "application/zip")
    except Exception:  # noqa: BLE001 - cache opsional; kegagalan tidak menggagalkan render

        logging.getLogger("usk.render").warning("gagal menyimpan cache render %s", document_id, exc_info=True)


_MARKER = re.compile(r"^% (node|section|page):(\S+)")


def locate_overflows(main_tex: str, overflows: list[tuple[float, int]], limit: int = 20) -> list[dict[str, Any]]:
    """Petakan baris main.tex yang melewati margin ke penanda terdekat sebelumnya (paragraf/bagian/halaman otomatis)."""
    lines = main_tex.splitlines()
    out: list[dict[str, Any]] = []
    seen: set[tuple] = set()
    for width, line in overflows:
        loc: dict[str, str | None] = {"section_id": None, "node_id": None, "page_key": None}
        for i in range(min(line, len(lines)) - 1, -1, -1):
            m = _MARKER.match(lines[i])
            if not m:
                continue
            kind, value = m.groups()
            if kind == "node":
                if loc["node_id"] is None:
                    loc["node_id"] = value
                continue                        # paragraf lain sebelumnya: terus cari penanda bagian
            if kind == "section":
                loc["section_id"] = value
            elif kind == "page" and loc["node_id"] is None:
                loc["page_key"] = value
            break
        key = (loc["node_id"], loc["section_id"], loc["page_key"])
        if key in seen:
            continue
        seen.add(key)
        out.append({"width_pt": round(width, 1), **loc})
        if len(out) >= limit:
            break
    return out


def execute_job(job_id: uuid.UUID, storage: Storage, settings: Settings) -> JobStatus | None:
    """Kerjakan job di luar request (tugas latar / worker Celery).

    - Satu dokumen dirender satu per satu (advisory lock PostgreSQL per dokumen): render kedua menunggu, lalu
      memakai berkas bantu render pertama sehingga cepat — tidak dua LaTeX berebut CPU/memori.
    - Status "running" di-commit segera agar pengguna melihat "Sedang dibuat", bukan "Mengantre".
    """
    from app.core.db import get_engine

    engine = get_engine()
    with Session(engine) as db:
        job = db.get(RenderJob, job_id)
        if job is None or job.status not in (JobStatus.queued, JobStatus.failed):
            return job.status if job else None
        lock_key = job.document_id.int % (2**63)
    with engine.connect() as lock_conn:
        lock_conn.execute(text("SELECT pg_advisory_lock(:k)"), {"k": lock_key})
        try:
            with Session(engine) as db, db.begin():
                job = db.get(RenderJob, job_id, with_for_update=True)
                if job is None or job.status not in (JobStatus.queued, JobStatus.failed):
                    return job.status if job else None
                _claim(job)
            with Session(engine) as db, db.begin():
                return run_render(db, job_id, storage, settings, claimed=True).status
        finally:
            lock_conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": lock_key})
            lock_conn.commit()


def _claim(job: RenderJob) -> None:
    job.status, job.started_at, job.attempt = JobStatus.running, datetime.now(UTC), job.attempt + 1
    job.worker_id = socket.gethostname()[:100]


def run_render(db: Session, job_id: uuid.UUID, storage: Storage, settings: Settings,
               claimed: bool = False) -> RenderJob:
    from uskrender.compiler import RenderError, compile_pdf
    from uskrender.generator import ValidationFailed, generate

    job = db.get(RenderJob, job_id)
    if job is None:
        raise NotFound("Job render tidak ditemukan.")
    if claimed:
        if job.status != JobStatus.running:
            return job
    else:
        if job.status not in (JobStatus.queued, JobStatus.failed):
            return job
        _claim(job)
    db.flush()

    doc = db.get(Document, job.document_id)
    revision = db.get(DocumentRevision, job.revision_id)
    version = db.get(TemplateVersion, job.template_version_id)
    template = db.get(Template, version.template_id) if version else None
    assert doc and revision and version and template
    snapshot, refs, cited, assets, logos = _inputs(db, doc, revision.content_json, version, template)
    used_refs = [r for r in refs if r["id"] in cited]
    ref_errors = reference_errors(used_refs)
    if ref_errors:
        _fail(job, "REFERENCE_INVALID", "; ".join(ref_errors[:5]))
        return job

    with tempfile.TemporaryDirectory(prefix="usk-render-") as tmp:
        asset_dir = Path(tmp) / "assets"
        asset_dir.mkdir()
        for name, f in [*assets.items(), *logos.items()]:
            try:
                data = storage.get(f.storage_key)
            except FileNotFoundError:
                _fail(job, "ASSET_MISSING", "Berkas gambar/logo untuk dokumen ini tidak ditemukan di penyimpanan. "
                      "Hubungi admin kampus untuk mengunggah ulang logo, atau sisipkan ulang gambarnya.")
                return job
            (asset_dir / f"{name}.{_EXT.get(f.mime_type, 'png')}").write_bytes(data)
        try:
            src = generate(revision.content_json, snapshot, used_refs, asset_dir, draft=job.kind == RenderKind.draft)
            result = compile_pdf(src, Path(tmp) / "out.pdf", step_timeout=settings.render_step_timeout_s,
                                 total_timeout=settings.render_total_timeout_s, max_pages=settings.render_max_pages,
                                 memory_mb=settings.render_memory_mb, warm=_load_warm(storage, doc.id, version.id))
            # Waktu tiap langkah (tex-1, biber, tex-2 …) untuk memantau kecepatan render.
            logging.getLogger("usk.render").info("render %s %s: %s halaman, %.1f s, langkah %s", job.kind, job.id,
                                                 result.page_count, result.seconds, result.steps)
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

            logging.getLogger("usk.render").exception("render job %s gagal", job.id)
            _fail(job, "INTERNAL", "Terjadi kesalahan pada server render. Coba lagi nanti atau hubungi admin.")
            return job
        _save_warm(storage, doc.id, version.id, result.aux_files)
        pdf = result.pdf_path.read_bytes()
        log_path = result.pdf_path.with_suffix(".log")
        pdf_file = _store(db, storage, f"renders/{job.id}/document.pdf", pdf, "application/pdf", "render_pdf",
                          f"{doc.title[:80]}.pdf")
        log_file = (_store(db, storage, f"renders/{job.id}/compile.log", log_path.read_bytes(), "text/plain",
                           "render_log", None) if log_path.is_file() else None)
        expires = (datetime.now(UTC) + timedelta(hours=settings.preview_retention_hours)
                   if job.kind in (RenderKind.preview, RenderKind.draft) else None)
        output = RenderOutput(render_job_id=job.id, pdf_file_id=pdf_file.id,
                              warnings=locate_overflows(src.main_tex, result.overflows),
                              parts=page_parts(src.parts, result.page_parts),
                              log_file_id=log_file.id if log_file else None,
                              cache_key=job.cache_key, page_count=result.page_count,
                              renderer_version=renderer_version(), engine=result.engine, expires_at=expires)
        db.add(output)
        db.flush()
        if job.kind in (RenderKind.export, RenderKind.draft):
            # PDF yang dikirim ke pembimbing tercatat di buku besar: keasliannya dapat diperiksa di /verifikasi.
            ledger.append(db, "render", pdf_file.sha256, document_id=doc.id, subject_id=output.id,
                          meta={"kind": str(job.kind), "revision_id": str(job.revision_id), "pages": result.page_count})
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
            "pdf_available": bool(out and (out.expires_at is None or out.expires_at > datetime.now(UTC))),
            "warnings": (out.warnings or []) if out else [],
            "parts": [{"id": p["id"], "label": p["label"], "pages": len(p["pages"])} for p in (out.parts or [])]
            if out else []}


def page_parts(parts: list[dict], per_page: list[str]) -> list[dict]:
    """Halaman PDF (mulai 1) tiap bagian dokumen; bagian tanpa halaman (mis. daftar kosong) tidak dicantumkan."""
    pages: dict[int, list[int]] = {}
    for page_no, mark in enumerate(per_page, start=1):
        if mark.isdigit() and int(mark) < len(parts):
            pages.setdefault(int(mark), []).append(page_no)
    return [{**parts[i], "pages": pages[i]} for i in sorted(pages)]


def excerpt_pdf(data: bytes, parts: list[dict], wanted: list[str]) -> bytes:
    """PDF berisi hanya halaman bagian yang dipilih (nomor halaman & daftar isi tetap seperti dokumen utuh)."""
    import io

    from pypdf import PdfReader, PdfWriter

    chosen = set(wanted)
    pages = sorted({n for p in parts if p["id"] in chosen for n in p["pages"]})
    if not pages:
        raise AppError("Pilih minimal satu bagian yang ada di PDF ini.", code="no_parts")
    reader, writer = PdfReader(io.BytesIO(data)), PdfWriter()
    for n in pages:
        writer.add_page(reader.pages[n - 1])
    if reader.metadata:
        writer.add_metadata({k: v for k, v in reader.metadata.items() if isinstance(v, str)})
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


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
