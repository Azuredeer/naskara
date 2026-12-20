import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session
from uskcore.validate import registry

from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.deps import Principal, current_principal
from app.core.enums import AppRole, VersionStatus
from app.core.errors import AppError, Forbidden, NotFound
from app.modules.access.service import active_roles
from app.modules.templates import catalog, pdf_structure, schemas, service
from app.modules.templates.models import Template, TemplateVersion
from app.modules.templates.public_catalog import public_catalog
from app.modules.templates.snapshot import build_snapshot

admin = APIRouter(prefix="/admin", tags=["templates"])
public = APIRouter(prefix="/templates", tags=["templates"])
catalog_router = APIRouter(prefix="/catalog", tags=["catalog"])


@catalog_router.get("/templates")
def public_templates(db: Session = DbSession) -> list[dict[str, Any]]:
    """Katalog publik (tanpa login): template terbit per universitas/fakultas/prodi."""
    return public_catalog(db)


def _readable(db: Session, version_id: uuid.UUID, p: Principal) -> tuple[TemplateVersion, Template]:
    v, t = service.get_version(db, version_id)
    service.require(db, p.user.id, service.READERS, t, "melihat template")
    return v, t


@admin.get("/templates", response_model=list[schemas.TemplateDetail])
def list_templates(p: Principal = Depends(current_principal), db: Session = DbSession):
    return service.list_templates(db, p.user.id)


@admin.post("/templates", response_model=schemas.VersionDetail, status_code=status.HTTP_201_CREATED)
def create_template(body: schemas.TemplateIn, p: Principal = Depends(current_principal), db: Session = DbSession):
    t, v = service.create_template(db, body, p.user.id)
    return service.version_detail(db, v, t)


@admin.post("/templates/from-guideline", response_model=schemas.FromGuidelineOut,
            status_code=status.HTTP_201_CREATED)
def create_from_guideline(body: schemas.FromGuidelineIn, p: Principal = Depends(current_principal),
                          db: Session = DbSession):
    """Template baru yang disusun manual dari pedoman: kerangka struktur (minimum, atau salinan template lain)
    + aturan yang otomatis ditautkan ke aturan pedoman yang sudah dicatat."""
    t, v, result = service.create_from_guideline(db, body, p.user.id)
    return schemas.FromGuidelineOut(detail=service.version_detail(db, v, t), link=result)


@admin.post("/template-versions/{version_id}/link-guideline", response_model=schemas.LinkResultOut)
def link_guideline(version_id: uuid.UUID, body: schemas.LinkGuidelineIn, p: Principal = Depends(current_principal),
                   db: Session = DbSession):
    """Tautkan (ulang) aturan template ke aturan pedoman setelah aturan pedoman ditambah/diperbaiki."""
    v, t = service.get_version(db, version_id)
    g = db.get(service.Guideline, body.guideline_id)
    if g is None:
        raise NotFound("Pedoman tidak ditemukan.")
    return service.link_guideline(db, v, t, g, p.user.id, overwrite=body.overwrite)


@admin.post("/templates/import", response_model=schemas.VersionDetail, status_code=status.HTTP_201_CREATED)
def import_template(body: schemas.ImportIn, p: Principal = Depends(current_principal), db: Session = DbSession):
    t, v = service.import_snapshot(db, body, p.user.id)
    return service.version_detail(db, v, t)


MAX_SAMPLE_PDF = 60 * 1024 * 1024


@admin.post("/templates/structure-from-pdf")
async def structure_from_pdf(file: UploadFile = File(...), include_headings: bool = Form(True),
                             p: Principal = Depends(current_principal), db: Session = DbSession) -> dict[str, Any]:
    """Usulan struktur dari contoh PDF (TA yang diterima / template resmi). Tidak menyimpan apa pun: admin meninjau
    usulan di editor struktur lalu menyimpannya seperti biasa."""
    from app.modules.guidelines.sources import SourceError, read_pdf

    if not any(r.role in (AppRole.template_admin, AppRole.super_admin) for r in active_roles(db, p.user.id)):
        raise Forbidden("Hanya admin template yang dapat memakai fitur ini.")
    data = await file.read(MAX_SAMPLE_PDF + 1)
    if len(data) > MAX_SAMPLE_PDF:
        raise AppError("Berkas terlalu besar (maksimal 60 MB).", code="file_too_large", status_code=413)
    if not data.startswith(b"%PDF"):
        raise AppError("Berkas bukan PDF.", code="not_pdf", status_code=422)
    try:
        pages, _scanned = read_pdf(data)
    except SourceError as e:
        raise AppError(str(e), code="pdf_unreadable", status_code=422) from e
    proposal = pdf_structure.propose(pages, include_headings=include_headings)
    out = proposal.as_dict()
    out["page_count"] = len(pages)
    out["errors"] = service.structure_errors(proposal.structure) if proposal.structure else []
    return out


@admin.get("/templates/{template_id}", response_model=schemas.TemplateDetail)
def get_template(template_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    t = service.get_template(db, template_id)
    service.require(db, p.user.id, service.READERS, t, "melihat template")
    return service.template_detail(db, t)


@admin.post("/templates/{template_id}/versions", response_model=schemas.VersionDetail,
            status_code=status.HTTP_201_CREATED)
def new_version(template_id: uuid.UUID, body: schemas.NewVersionIn, p: Principal = Depends(current_principal),
                db: Session = DbSession):
    t = service.get_template(db, template_id)
    v = service.new_version(db, t, body, p.user.id)
    return service.version_detail(db, v, t)


@admin.get("/template-versions/{version_id}", response_model=schemas.VersionDetail)
def version_detail(version_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    v, t = _readable(db, version_id, p)
    return service.version_detail(db, v, t)


@admin.patch("/template-versions/{version_id}", response_model=schemas.VersionDetail)
def update_version(version_id: uuid.UUID, body: schemas.VersionPatch, p: Principal = Depends(current_principal),
                   db: Session = DbSession):
    v, t = service.get_version(db, version_id)
    service.update_version(db, v, t, body, p.user.id)
    return service.version_detail(db, v, t)


@admin.delete("/template-versions/{version_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_version(version_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    v, t = service.get_version(db, version_id)
    service.delete_version(db, v, t, p.user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin.get("/template-versions/{version_id}/snapshot")
def snapshot(version_id: uuid.UUID, p: Principal = Depends(current_principal),
             db: Session = DbSession) -> dict[str, Any]:
    v, _ = _readable(db, version_id, p)
    return build_snapshot(db, v).snapshot


@admin.get("/template-versions/{version_id}/check", response_model=schemas.CheckOut)
def check(version_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession,
          settings: Settings = Depends(get_settings)):
    v, _ = _readable(db, version_id, p)
    return service.check(db, v, settings.environment)


@admin.put("/template-versions/{version_id}/structure", response_model=schemas.VersionDetail)
def set_structure(version_id: uuid.UUID, body: schemas.StructureIn, p: Principal = Depends(current_principal),
                  db: Session = DbSession):
    v, t = service.get_version(db, version_id)
    service.set_structure(db, v, t, body.structure, p.user.id)
    return service.version_detail(db, v, t)


@admin.put("/template-versions/{version_id}/rules/{rule_key}", response_model=schemas.RuleRowOut)
def set_rule(version_id: uuid.UUID, rule_key: str, body: schemas.RuleSetIn, p: Principal = Depends(current_principal),
             db: Session = DbSession):
    v, t = service.get_version(db, version_id)
    service.set_rule(db, v, t, rule_key, body, p.user.id)
    return next(r for r in service.version_detail(db, v, t).rules if r.rule_key == rule_key)


@admin.delete("/template-versions/{version_id}/rules/{rule_key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(version_id: uuid.UUID, rule_key: str, p: Principal = Depends(current_principal),
                db: Session = DbSession):
    v, t = service.get_version(db, version_id)
    service.delete_rule(db, v, t, rule_key, p.user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin.put("/template-versions/{version_id}/extends", response_model=schemas.VersionDetail)
def set_extends(version_id: uuid.UUID, body: schemas.ExtendsIn, p: Principal = Depends(current_principal),
                db: Session = DbSession):
    v, t = service.get_version(db, version_id)
    service.set_extends(db, v, t, body.parents, p.user.id)
    return service.version_detail(db, v, t)


@admin.post("/template-versions/{version_id}/submit", response_model=schemas.VersionDetail)
def submit(version_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession,
           settings: Settings = Depends(get_settings)):
    v, t = service.get_version(db, version_id)
    service.submit(db, v, t, p.user.id, settings.environment)
    return service.version_detail(db, v, t)


@admin.post("/template-versions/{version_id}/reviews", response_model=schemas.ApprovalOut,
            status_code=status.HTTP_201_CREATED)
def review(version_id: uuid.UUID, body: schemas.ReviewIn, p: Principal = Depends(current_principal),
           db: Session = DbSession):
    v, t = service.get_version(db, version_id)
    return service.review(db, v, t, body, p.user.id)


@admin.post("/template-versions/{version_id}/publish", response_model=schemas.VersionDetail)
def publish(version_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession,
            settings: Settings = Depends(get_settings)):
    v, t = service.get_version(db, version_id)
    service.publish(db, v, t, p.user.id, settings.environment)
    return service.version_detail(db, v, t)


@admin.post("/template-versions/{version_id}/archive", response_model=schemas.VersionDetail)
def archive(version_id: uuid.UUID, p: Principal = Depends(current_principal), db: Session = DbSession):
    v, t = service.get_version(db, version_id)
    service.archive(db, v, t, p.user.id)
    return service.version_detail(db, v, t)


@public.get("/rule-registry")
def rule_registry(_: Principal = Depends(current_principal)) -> dict[str, Any]:
    """Daftar parameter yang dapat diatur (bukan nilai USK); dipakai editor nilai di UI admin."""
    return registry()


@public.get("/section-catalog")
def section_catalog(_: Principal = Depends(current_principal)) -> list[dict[str, Any]]:
    """Bagian siap pakai untuk editor struktur visual (disesuaikan admin dengan peraturan kampusnya)."""
    return catalog.catalog()


# --- untuk semua pengguna login (mahasiswa memilih template di M4) ---

@public.get("/published", response_model=list[schemas.PublishedTemplateOut])
def published(_: Principal = Depends(current_principal), db: Session = DbSession):
    return service.published_templates(db)


@public.get("/versions/{version_id}")
def published_snapshot(version_id: uuid.UUID, _: Principal = Depends(current_principal),
                       db: Session = DbSession) -> dict[str, Any]:
    v, _t = service.get_version(db, version_id)
    if v.status not in (VersionStatus.published, VersionStatus.archived) or v.resolved_config_json is None:
        raise NotFound("Versi template tidak ditemukan.")
    return v.resolved_config_json
