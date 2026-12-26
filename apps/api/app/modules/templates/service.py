"""Template & versi: draft -> in_review -> published -> archived (desain §4.5, ADR-004/005).

Immutability dijaga dua lapis: pemeriksaan status di sini dan trigger DB (migrasi 0005)."""

import re
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session
from uskcore.canonical import content_hash
from uskcore.publish import publish_blockers
from uskcore.validate import (
    check_rule_value,
    layout_pack_manifest,
    registry,
    registry_version,
    schema_errors,
    template_schema_version,
    validate_template,
)

from app.core.enums import AppRole, ApprovalDecision, RuleStatus, ScopeType, VersionStatus
from app.core.errors import AppError, Conflict, Forbidden, NotFound
from app.modules.access import service as access
from app.modules.audit.service import record
from app.modules.guidelines.models import Guideline, GuidelineRule
from app.modules.org.models import DocumentType
from app.modules.templates import catalog, schemas
from app.modules.templates.models import (
    Template,
    TemplateApproval,
    TemplateVersion,
    TemplateVersionExtends,
    TemplateVersionRule,
)
from app.modules.templates.snapshot import (
    build_snapshot,
    options_json,
    parents_of,
    rows_from_snapshot_rules,
    rule_rows,
    version_ref,
)

EDITORS = {AppRole.template_admin}
REVIEWERS = {AppRole.template_approver}
READERS = EDITORS | REVIEWERS


def scope_of(t: Template) -> access.Scope:
    return access.Scope(t.scope_type, t.scope_id)


def get_template(db: Session, template_id: uuid.UUID) -> Template:
    t = db.get(Template, template_id)
    if t is None:
        raise NotFound("Template tidak ditemukan.")
    return t


def get_version(db: Session, version_id: uuid.UUID) -> tuple[TemplateVersion, Template]:
    v = db.get(TemplateVersion, version_id)
    if v is None:
        raise NotFound("Versi template tidak ditemukan.")
    return v, db.get(Template, v.template_id)  # type: ignore[return-value]


def require(db: Session, user_id: uuid.UUID, roles: set[AppRole], t: Template, action: str) -> None:
    access.require_scope_role(db, user_id, roles, scope_of(t), action)


def _require_draft(v: TemplateVersion) -> None:
    if v.status != VersionStatus.draft:
        raise Conflict(f"Versi berstatus {v.status.value} tidak dapat diubah. Buat versi baru.",
                       code="version_not_draft")


def _document_type(db: Session, code: str) -> DocumentType:
    dt = db.scalar(select(DocumentType).where(DocumentType.code == code))
    if dt is None:
        raise AppError(f"Jenis dokumen '{code}' tidak dikenal.", code="unknown_document_type", status_code=422)
    return dt


def structure_errors(structure: list[dict[str, Any]] | None) -> list[str]:
    if structure is None:
        return []
    probe = {"schema_version": template_schema_version(), "rules": {}, "structure": structure,
             "template": {"code": "PROBE", "name": "p", "document_type": "undergraduate_thesis", "version": "0.0.0",
                          "status": "draft", "is_dummy": True, "layout_pack": {"name": "p", "version": "0.0.0"}}}
    errs = [e for e in schema_errors(probe) if e.startswith(("structure", "(root)"))]
    keys = [s.get("key") for s in structure]
    if len(keys) != len(set(keys)):
        errs.append("structure: key duplikat")
    return errs


def _raise_if(errors: list[str], message: str, code: str) -> None:
    if errors:
        raise AppError(message, code=code, details=errors, status_code=422)


def _new_version_row(t: Template, *, version: str, layout_pack: schemas.LayoutPackIn, is_dummy: bool,
                     structure: list | None, actor_id: uuid.UUID, based_on: uuid.UUID | None = None) -> TemplateVersion:
    return TemplateVersion(template_id=t.id, version=version, status=VersionStatus.draft,
                           schema_version=template_schema_version(), registry_version=registry_version(),
                           layout_pack_name=layout_pack.name, layout_pack_version=layout_pack.version,
                           is_dummy=is_dummy, structure_json=structure, created_by=actor_id,
                           based_on_version_id=based_on)


def _version_exists(db: Session, t: Template, version: str) -> None:
    if db.scalar(select(TemplateVersion.id).where(TemplateVersion.template_id == t.id,
                                                  TemplateVersion.version == version)):
        raise Conflict(f"Versi {version} sudah ada untuk template {t.code}.", code="duplicate_version")


# --- template ---------------------------------------------------------------------------

def list_templates(db: Session, user_id: uuid.UUID) -> list[schemas.TemplateDetail]:
    return [template_detail(db, t) for t in db.scalars(select(Template).order_by(Template.code))
            if access.has_role(db, user_id, READERS, scope_of(t))]


def template_detail(db: Session, t: Template) -> schemas.TemplateDetail:
    versions = db.scalars(select(TemplateVersion).where(TemplateVersion.template_id == t.id)
                          .order_by(TemplateVersion.created_at))
    return schemas.TemplateDetail(**schemas.TemplateOut.model_validate(t).model_dump(),
                                  versions=[schemas.VersionOut.model_validate(v) for v in versions])


def create_template(db: Session, body: schemas.TemplateIn, actor_id: uuid.UUID) -> tuple[Template, TemplateVersion]:
    scope = access.Scope(body.scope_type, body.scope_id)
    access.validate_scope(db, scope)
    access.require_scope_role(db, actor_id, EDITORS, scope, "membuat template")
    if db.scalar(select(Template.id).where(Template.code == body.code)):
        raise Conflict("Kode template sudah dipakai.", code="duplicate_code")
    _raise_if(structure_errors(body.structure), "Struktur dokumen tidak valid.", "invalid_structure")
    t = Template(code=body.code, name=body.name, scope_type=body.scope_type, scope_id=body.scope_id,
                 document_type_id=_document_type(db, body.document_type).id, variant=body.variant,
                 is_base=body.is_base, created_by=actor_id)
    db.add(t)
    db.flush()
    v = _new_version_row(t, version=body.version, layout_pack=body.layout_pack, is_dummy=body.is_dummy,
                         structure=body.structure, actor_id=actor_id)
    db.add(v)
    db.flush()
    record(db, action="template.created", entity_type="template", entity_id=t.id, actor_id=actor_id, code=t.code,
           version=v.version)
    return t, v


def import_snapshot(db: Session, body: schemas.ImportIn,
                    actor_id: uuid.UUID | None) -> tuple[Template, TemplateVersion]:
    """Impor snapshot template.schema.json menjadi versi draft. Template dibuat bila kodenya baru.
    actor_id None = dijalankan CLI operator (seed), tanpa pemeriksaan peran."""
    snap = body.snapshot
    _raise_if([f"template: {e}" for e in schema_errors(snap)], "Snapshot template tidak valid.", "invalid_snapshot")
    meta = snap["template"]
    scope = access.Scope(body.scope_type, body.scope_id)
    access.validate_scope(db, scope)
    if actor_id is not None:
        access.require_scope_role(db, actor_id, EDITORS, scope, "mengimpor template")

    t = db.scalar(select(Template).where(Template.code == meta["code"]))
    if t is None:
        t = Template(code=meta["code"], name=meta["name"], scope_type=scope.type, scope_id=scope.id,
                     document_type_id=_document_type(db, meta["document_type"]).id, variant=meta.get("variant"),
                     is_base=body.is_base, created_by=actor_id)
        db.add(t)
        db.flush()
    elif (t.scope_type, t.scope_id) != (scope.type, scope.id):
        raise Conflict("Template dengan kode ini sudah ada di scope lain.", code="scope_mismatch")
    _version_exists(db, t, meta["version"])

    v = _new_version_row(t, version=meta["version"], layout_pack=schemas.LayoutPackIn(**meta["layout_pack"]),
                         is_dummy=meta["is_dummy"], structure=snap["structure"], actor_id=actor_id)
    v.format_options_json = snap.get("options") or None
    db.add(v)
    db.flush()
    rows, errors = rows_from_snapshot_rules(db, v.id, snap["rules"], is_dummy=v.is_dummy)
    errors += option_rule_errors(db, t, v)
    errors += _foreign_guideline_errors(db, t, [r.guideline_rule_id for r in rows if r.guideline_rule_id])
    _raise_if(errors, "Aturan pada snapshot tidak dapat ditautkan ke pedoman.", "rule_link_failed")
    db.add_all(rows)
    db.flush()
    record(db, action="template.imported", entity_type="template_version", entity_id=v.id, actor_id=actor_id,
           code=t.code, version=v.version, rules=len(rows))
    return t, v


def option_rule_errors(db: Session, t: Template, v: TemplateVersion) -> list[str]:
    """Aturan pilihan format harus merujuk aturan pedoman yang sah. Pedomannya boleh pedoman scope template, scope di
    atasnya, atau scope di bawahnya (mis. pedoman prodi sebagai pilihan "format prodi" pada template fakultas)."""
    if not v.format_options_json:
        return []
    _, errors = options_json(db, v.format_options_json, is_dummy=v.is_dummy)
    codes = {(r.get("source") or {}).get("guideline_rule_id") for o in v.format_options_json for c in o["choices"]
             for r in (c.get("rules") or {}).values()} - {None}
    if codes:
        mine = scope_of(t)
        stmt = (select(GuidelineRule.code, Guideline.scope_type, Guideline.scope_id, Guideline.code)
                .join(Guideline, Guideline.id == GuidelineRule.guideline_id).where(GuidelineRule.code.in_(codes)))
        for code, stype, sid, gcode in db.execute(stmt):
            theirs = access.Scope(stype, sid)
            if theirs not in access.ancestors(db, mine) and mine not in access.ancestors(db, theirs):
                errors.append(f"pilihan format: aturan {code}: pedoman {gcode} tidak berlaku untuk scope template ini")
    return errors


def _foreign_guideline_errors(db: Session, t: Template, rule_ids: list[uuid.UUID]) -> list[str]:
    """Aturan pedoman hanya boleh dipakai template di scope pedoman itu atau di bawahnya."""
    if not rule_ids:
        return []
    allowed = access.ancestors(db, scope_of(t))
    stmt = (select(GuidelineRule.code, Guideline.scope_type, Guideline.scope_id, Guideline.code)
            .join(Guideline, Guideline.id == GuidelineRule.guideline_id).where(GuidelineRule.id.in_(rule_ids)))
    return [f"aturan {code}: pedoman {gcode} tidak berlaku untuk scope template ini"
            for code, stype, sid, gcode in db.execute(stmt) if access.Scope(stype, sid) not in allowed]


def new_version(db: Session, t: Template, body: schemas.NewVersionIn, actor_id: uuid.UUID) -> TemplateVersion:
    require(db, actor_id, EDITORS, t, "membuat versi template")
    _version_exists(db, t, body.version)
    if body.based_on_version_id:
        base, bt = get_version(db, body.based_on_version_id)
        if bt.id != t.id:
            raise AppError("Versi dasar harus dari template yang sama.", code="foreign_base", status_code=422)
    else:
        found = db.scalar(select(TemplateVersion).where(TemplateVersion.template_id == t.id)
                          .order_by(TemplateVersion.created_at.desc()).limit(1))
        if found is None:
            raise NotFound("Template belum punya versi untuk dijadikan dasar.")
        base = found
    v = _new_version_row(t, version=body.version, actor_id=actor_id, is_dummy=base.is_dummy,
                         layout_pack=schemas.LayoutPackIn(name=base.layout_pack_name, version=base.layout_pack_version),
                         structure=base.structure_json, based_on=base.id)
    v.format_options_json = base.format_options_json
    db.add(v)
    db.flush()
    for row, _ in rule_rows(db, base):
        db.add(TemplateVersionRule(template_version_id=v.id, rule_key=row.rule_key, value=row.value,
                                   status=row.status, guideline_rule_id=row.guideline_rule_id,
                                   override_reason=row.override_reason, note=row.note))
    for ext, _, _ in parents_of(db, base):
        db.add(TemplateVersionExtends(child_version_id=v.id, parent_version_id=ext.parent_version_id,
                                      priority=ext.priority))
    db.flush()
    resync_rows(db, v)
    record(db, action="template_version.created", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, version=v.version, based_on=str(base.id))
    return v


def resync_rows(db: Session, v: TemplateVersion) -> None:
    """Samakan nilai/status baris draft dengan aturan pedoman terkini."""
    for row, gr in rule_rows(db, v):
        if gr is not None and (row.value != gr.candidate_value or row.status != gr.status):
            row.value, row.status = gr.candidate_value, gr.status
    db.flush()


# --- isi versi (hanya draft) -----------------------------------------------------------------

def update_version(db: Session, v: TemplateVersion, t: Template, body: schemas.VersionPatch,
                   actor_id: uuid.UUID) -> TemplateVersion:
    require(db, actor_id, EDITORS, t, "mengubah versi template")
    _require_draft(v)
    if body.layout_pack:
        v.layout_pack_name, v.layout_pack_version = body.layout_pack.name, body.layout_pack.version
    if body.is_dummy is not None and body.is_dummy != v.is_dummy:
        if not body.is_dummy and any(r.status == RuleStatus.dummy for r, _ in rule_rows(db, v)):
            raise Conflict("Masih ada aturan berstatus dummy; hapus dulu sebelum menandai bukan DUMMY.",
                           code="dummy_rules_present")
        v.is_dummy = body.is_dummy
    record(db, action="template_version.updated", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, **body.model_dump(exclude_unset=True, mode="json"))
    return v


def set_structure(db: Session, v: TemplateVersion, t: Template, structure: list | None,
                  actor_id: uuid.UUID) -> TemplateVersion:
    require(db, actor_id, EDITORS, t, "mengubah struktur template")
    _require_draft(v)
    _raise_if(structure_errors(structure), "Struktur dokumen tidak valid.", "invalid_structure")
    v.structure_json = structure
    record(db, action="template_version.structure_updated", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, items=len(structure or []))
    return v


def set_rule(db: Session, v: TemplateVersion, t: Template, key: str, body: schemas.RuleSetIn,
             actor_id: uuid.UUID) -> TemplateVersionRule:
    require(db, actor_id, EDITORS, t, "mengubah aturan template")
    _require_draft(v)
    if key not in registry()["rules"]:
        raise AppError(f"Rule '{key}' tidak terdaftar di rule registry.", code="unknown_rule_key", status_code=422)
    row = db.scalar(select(TemplateVersionRule).where(TemplateVersionRule.template_version_id == v.id,
                                                      TemplateVersionRule.rule_key == key))
    if row is None:
        # Status awal wajib terisi: kueri berikutnya memicu autoflush sebelum status final ditetapkan.
        row = TemplateVersionRule(template_version_id=v.id, rule_key=key, status=RuleStatus.unknown)
        db.add(row)

    if body.guideline_rule_id:
        gr = db.get(GuidelineRule, body.guideline_rule_id)
        if gr is None:
            raise NotFound("Aturan pedoman tidak ditemukan.")
        if gr.rule_key != key:
            raise AppError(f"Aturan pedoman {gr.code} adalah untuk '{gr.rule_key}', bukan '{key}'.",
                           code="rule_key_mismatch", status_code=422)
        if gr.status == RuleStatus.deprecated:
            raise Conflict(f"Aturan pedoman {gr.code} sudah deprecated.", code="rule_deprecated")
        _raise_if(_foreign_guideline_errors(db, t, [gr.id]), "Pedoman tidak berlaku untuk template ini.",
                  "foreign_guideline")
        row.guideline_rule_id, row.value, row.status = gr.id, gr.candidate_value, gr.status
    elif body.value is None:
        row.guideline_rule_id, row.value, row.status = None, None, RuleStatus.unknown
    else:
        if not v.is_dummy:
            raise AppError("Nilai tanpa sumber pedoman hanya diizinkan pada template DUMMY. "
                           "Tautkan ke aturan pedoman.", code="source_required", status_code=422)
        problem = check_rule_value(key, body.value)
        if problem:
            raise AppError(f"Nilai '{key}' tidak valid: {problem}", code="invalid_rule_value", status_code=422)
        row.guideline_rule_id, row.value, row.status = None, body.value, RuleStatus.dummy
    row.override_reason, row.note = body.override_reason, body.note
    db.flush()
    record(db, action="template_version.rule_set", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, rule_key=key,
           guideline_rule_id=str(body.guideline_rule_id) if body.guideline_rule_id else None)
    return row


def delete_rule(db: Session, v: TemplateVersion, t: Template, key: str, actor_id: uuid.UUID) -> None:
    require(db, actor_id, EDITORS, t, "menghapus aturan template")
    _require_draft(v)
    row = db.scalar(select(TemplateVersionRule).where(TemplateVersionRule.template_version_id == v.id,
                                                      TemplateVersionRule.rule_key == key))
    if row is None:
        raise NotFound(f"Rule '{key}' tidak ada di versi ini.")
    db.delete(row)
    record(db, action="template_version.rule_deleted", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, rule_key=key)


def is_general_for(db: Session, parent: Template, child: Template) -> bool:
    """Template umum (cakupan fakultas/universitas) boleh menjadi induk template di bawah cakupannya, mis. template
    prodi yang menambahkan ketentuan khusus prodi di atas template umum fakultas. Template prodi tidak bisa jadi
    induk."""
    return (parent.scope_type in (ScopeType.faculty, ScopeType.university)
            and scope_of(parent) in access.ancestors(db, scope_of(child)))


def set_extends(db: Session, v: TemplateVersion, t: Template, items: list[schemas.ExtendsItem],
                actor_id: uuid.UUID) -> None:
    require(db, actor_id, EDITORS, t, "mengatur induk template")
    _require_draft(v)
    if len({i.parent_version_id for i in items}) != len(items):
        raise AppError("Induk duplikat.", code="duplicate_parent", status_code=422)
    for i in items:
        pv, pt = get_version(db, i.parent_version_id)
        if pt.id == t.id:
            raise AppError("Template tidak dapat mewarisi dirinya sendiri.", code="self_extends", status_code=422)
        if not (pt.is_base or is_general_for(db, pt, t)):
            raise AppError(f"{pt.code} bukan base template atau template umum fakultas/universitas di atas "
                           "template ini.", code="not_base_template", status_code=422)
        if pv.status != VersionStatus.published:
            raise AppError(f"Induk {version_ref(pt, pv)} harus published.", code="parent_not_published",
                           status_code=422)
    for ext, _, _ in parents_of(db, v):
        db.delete(ext)
    db.flush()
    db.add_all(TemplateVersionExtends(child_version_id=v.id, parent_version_id=i.parent_version_id,
                                      priority=i.priority) for i in items)
    db.flush()
    record(db, action="template_version.extends_set", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, parents=[str(i.parent_version_id) for i in items])


def delete_version(db: Session, v: TemplateVersion, t: Template, actor_id: uuid.UUID) -> None:
    require(db, actor_id, EDITORS, t, "menghapus versi template")
    _require_draft(v)
    record(db, action="template_version.deleted", entity_type="template", entity_id=t.id, actor_id=actor_id,
           version=v.version)
    db.delete(v)


# --- pemeriksaan ------------------------------------------------------------------------------

def _stale_rows(db: Session, v: TemplateVersion) -> list[str]:
    return [f"Rule '{row.rule_key}': aturan pedoman {gr.code} berubah sejak versi diajukan "
            f"({row.status.value} → {gr.status.value}); kembalikan ke draft untuk menyinkronkan"
            for row, gr in rule_rows(db, v)
            if gr is not None and (row.value != gr.candidate_value or row.status != gr.status)]


def check(db: Session, v: TemplateVersion, environment: str) -> schemas.CheckOut:
    built = build_snapshot(db, v)
    render = built.errors + validate_template(built.snapshot).errors
    blockers = list(dict.fromkeys(built.errors + publish_blockers(built.snapshot, environment)))
    if v.status == VersionStatus.in_review:
        blockers += _stale_rows(db, v)
    if v.status in (VersionStatus.published, VersionStatus.archived):
        blockers = [f"Versi sudah {v.status.value}"]
    return schemas.CheckOut(renderable=not render, publishable=not blockers, render_errors=render,
                            publish_blockers=blockers)


# --- alur kerja ---------------------------------------------------------------------------------

def submit(db: Session, v: TemplateVersion, t: Template, actor_id: uuid.UUID, environment: str) -> TemplateVersion:
    require(db, actor_id, EDITORS, t, "mengajukan review")
    _require_draft(v)
    resync_rows(db, v)
    result = check(db, v, environment)
    _raise_if(result.render_errors, "Versi belum dapat dirender; perbaiki dulu sebelum diajukan.", "not_renderable")
    v.status, v.submitted_at = VersionStatus.in_review, datetime.now(UTC)
    record(db, action="template_version.submitted", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, publish_blockers=len(result.publish_blockers))
    return v


def review(db: Session, v: TemplateVersion, t: Template, body: schemas.ReviewIn,
           actor_id: uuid.UUID) -> TemplateApproval:
    require(db, actor_id, REVIEWERS, t, "me-review template")
    if v.status != VersionStatus.in_review:
        raise Conflict("Hanya versi in_review yang dapat di-review.", code="version_not_in_review")
    if v.created_by == actor_id:
        raise Forbidden("Pembuat versi tidak boleh me-review versinya sendiri.", code="self_review")
    if body.decision != ApprovalDecision.approve and not body.notes:
        raise AppError("Catatan wajib diisi bila meminta perubahan atau menolak.", code="notes_required",
                       status_code=422)
    a = TemplateApproval(template_version_id=v.id, reviewer_id=actor_id, decision=body.decision, notes=body.notes,
                         decided_at=datetime.now(UTC))
    db.add(a)
    db.flush()
    if body.decision == ApprovalDecision.request_changes:
        v.status, v.submitted_at = VersionStatus.draft, None
        db.flush()
        resync_rows(db, v)
    elif body.decision == ApprovalDecision.reject:
        v.status, v.archived_at = VersionStatus.archived, datetime.now(UTC)
    record(db, action=f"template_version.review_{body.decision.value}", entity_type="template_version",
           entity_id=v.id, actor_id=actor_id, notes=body.notes)
    return a


def publish(db: Session, v: TemplateVersion, t: Template, actor_id: uuid.UUID, environment: str) -> TemplateVersion:
    require(db, actor_id, REVIEWERS, t, "menerbitkan template")
    if v.status != VersionStatus.in_review:
        raise Conflict("Hanya versi in_review yang dapat diterbitkan.", code="version_not_in_review")
    if v.created_by == actor_id:
        raise Forbidden("Pembuat versi tidak boleh menerbitkan versinya sendiri.", code="self_publish")
    latest = db.scalar(select(TemplateApproval).where(TemplateApproval.template_version_id == v.id)
                       .order_by(TemplateApproval.decided_at.desc()).limit(1))
    if latest is None or latest.decision != ApprovalDecision.approve or (
            v.submitted_at is not None and latest.decided_at < v.submitted_at):
        raise Conflict("Versi belum disetujui reviewer sejak terakhir diajukan.", code="not_approved")
    result = check(db, v, environment)
    _raise_if(result.publish_blockers, "Versi belum memenuhi syarat publikasi.", "publish_blocked")

    built = build_snapshot(db, v)
    snapshot = {**built.snapshot, "template": {**built.snapshot["template"], "status": "published"}}
    v.resolved_config_json, v.resolution_trace_json = snapshot, built.trace
    v.content_hash = content_hash(snapshot)
    v.status, v.published_by, v.published_at = VersionStatus.published, actor_id, datetime.now(UTC)
    record(db, action="template_version.published", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, content_hash=v.content_hash, ref=version_ref(t, v))
    return v


def archive(db: Session, v: TemplateVersion, t: Template, actor_id: uuid.UUID) -> TemplateVersion:
    require(db, actor_id, READERS, t, "mengarsipkan versi template")
    if v.status == VersionStatus.archived:
        raise Conflict("Versi sudah diarsipkan.", code="already_archived")
    v.status, v.archived_at = VersionStatus.archived, datetime.now(UTC)
    record(db, action="template_version.archived", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id)
    return v


# --- tampilan -----------------------------------------------------------------------------------

def version_detail(db: Session, v: TemplateVersion, t: Template) -> schemas.VersionDetail:
    reg = registry()["rules"]
    rules = [schemas.RuleRowOut(rule_key=row.rule_key, value=row.value, status=row.status,
                                required=bool(reg.get(row.rule_key, {}).get("required")),
                                guideline_rule_id=row.guideline_rule_id,
                                guideline_rule_code=gr.code if gr else None,
                                source_page=gr.source_page if gr else None,
                                source_quote=gr.source_quote if gr else None,
                                override_reason=row.override_reason,
                                note=row.note if row.note is not None else (gr.note if gr else None))
             for row, gr in rule_rows(db, v)]
    approvals = db.scalars(select(TemplateApproval).where(TemplateApproval.template_version_id == v.id)
                           .order_by(TemplateApproval.decided_at))
    return schemas.VersionDetail(
        template=schemas.TemplateOut.model_validate(t), version=schemas.VersionOut.model_validate(v), rules=rules,
        structure=v.structure_json,
        options=v.format_options_json,
        extends=[schemas.ExtendsOut(parent_version_id=pv.id, parent_ref=version_ref(pt, pv), priority=e.priority)
                 for e, pv, pt in parents_of(db, v)],
        approvals=[schemas.ApprovalOut.model_validate(a) for a in approvals])


def published_templates(db: Session) -> list[schemas.PublishedTemplateOut]:
    stmt = (select(TemplateVersion, Template, DocumentType)
            .join(Template, Template.id == TemplateVersion.template_id)
            .join(DocumentType, DocumentType.id == Template.document_type_id)
            .where(TemplateVersion.status == VersionStatus.published, Template.is_base.is_(False))
            .order_by(Template.code, TemplateVersion.published_at.desc()))
    return [schemas.PublishedTemplateOut(version_id=v.id, template_id=t.id, code=t.code, name=t.name,
                                         version=v.version, document_type=dt.code, variant=t.variant,
                                         scope_type=t.scope_type, scope_id=t.scope_id,
                                         published_at=v.published_at, content_hash=v.content_hash)
            for v, t, dt in db.execute(stmt)]


# --- penyusunan manual dari pedoman --------------------------------------------------------------

_STATUS_RANK = {RuleStatus.approved: 3, RuleStatus.verified: 2, RuleStatus.extracted: 1, RuleStatus.unknown: 0}

# Kerangka minimum bila tidak menyalin template lain: admin melengkapinya sesuai peraturan.
_MIN_SKELETON = ("title_page", "approval_page", "toc", "chapter", "bibliography")


def _skeleton() -> list[dict[str, Any]]:
    by_type = {c["type"]: c["item"] for c in catalog.catalog()}
    out = []
    for t in _MIN_SKELETON:
        item = dict(by_type[t])
        if t == "chapter":
            item["key"] = "chapter_1"
        out.append(item)
    return out


def best_rules(db: Session, guideline_id: uuid.UUID) -> dict[str, GuidelineRule]:
    """Satu aturan per kunci: status tertinggi (approved > verified > extracted), lalu yang terbaru."""
    best: dict[str, GuidelineRule] = {}
    for r in db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == guideline_id,
                                                    GuidelineRule.status != RuleStatus.deprecated)
                        .order_by(GuidelineRule.created_at)):
        cur = best.get(r.rule_key)
        if cur is None or (_STATUS_RANK.get(r.status, 0), r.created_at) >= (_STATUS_RANK.get(cur.status, 0),
                                                                            cur.created_at):
            best[r.rule_key] = r
    return best


def link_guideline(db: Session, v: TemplateVersion, t: Template, guideline: Guideline, actor_id: uuid.UUID,
                   overwrite: bool = False) -> dict[str, list[str]]:
    """Tautkan aturan template ke aturan pedoman (per kunci). Kunci tanpa aturan pedoman tidak disentuh."""
    require(db, actor_id, EDITORS, t, "menautkan aturan template")
    _require_draft(v)
    existing = {r.rule_key: r for r in db.scalars(select(TemplateVersionRule)
                                                  .where(TemplateVersionRule.template_version_id == v.id))}
    linked, skipped = [], []
    for key, gr in sorted(best_rules(db, guideline.id).items()):
        if key not in registry()["rules"]:
            skipped.append(key)
            continue
        row = existing.get(key)
        if row is not None and row.guideline_rule_id is not None and not overwrite:
            skipped.append(key)
            continue
        set_rule(db, v, t, key, schemas.RuleSetIn(guideline_rule_id=gr.id), actor_id)
        linked.append(key)
    record(db, action="template.linked_guideline", entity_type="template_version", entity_id=v.id,
           actor_id=actor_id, guideline=guideline.code, linked=len(linked), skipped=len(skipped))
    return {"linked": linked, "skipped": skipped}


def create_from_guideline(db: Session, body: schemas.FromGuidelineIn,
                          actor_id: uuid.UUID) -> tuple[Template, TemplateVersion, dict[str, list[str]]]:
    g = db.get(Guideline, body.guideline_id)
    if g is None:
        raise NotFound("Pedoman tidak ditemukan.")
    scope_type = body.scope_type or g.scope_type
    scope_id = body.scope_id if body.scope_type else g.scope_id
    if body.copy_structure_from_version_id:
        src_v, src_t = get_version(db, body.copy_structure_from_version_id)
        if src_v.status != VersionStatus.published:
            require(db, actor_id, READERS, src_t, "menyalin struktur template")
        structure = catalog.strip_sources(src_v.structure_json)
    else:
        structure = _skeleton()
    code = body.code or re.sub(r"[^A-Z0-9-]+", "-", f"{g.code}-{body.document_type}".upper()).strip("-")[:64]
    manifest = layout_pack_manifest("basic") or {"version": "0.0.0"}
    t, v = create_template(db, schemas.TemplateIn(
        code=code, name=body.name, scope_type=scope_type, scope_id=scope_id, document_type=body.document_type,
        variant=body.variant, layout_pack=schemas.LayoutPackIn(name="basic", version=manifest["version"]),
        structure=structure), actor_id)
    result = link_guideline(db, v, t, g, actor_id)
    return t, v, result
