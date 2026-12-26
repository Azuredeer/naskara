"""Pedoman, aturan pedoman (dengan provenance), dan isu/konflik pedoman."""

import uuid
from collections import Counter
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session
from uskcore.validate import check_rule_value

from app.core.enums import AppRole, IssueStatus, RuleStatus, VersionStatus
from app.core.errors import AppError, Conflict, NotFound
from app.modules.access import service as access
from app.modules.audit.service import record
from app.modules.guidelines import schemas
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.templates.models import TemplateVersion, TemplateVersionRule

EDITORS = {AppRole.template_admin}
REVIEWERS = {AppRole.template_approver}
READERS = EDITORS | REVIEWERS


def scope_of(g: Guideline) -> access.Scope:
    return access.Scope(g.scope_type, g.scope_id)


def get_guideline(db: Session, guideline_id: uuid.UUID) -> Guideline:
    g = db.get(Guideline, guideline_id)
    if g is None:
        raise NotFound("Pedoman tidak ditemukan.")
    return g


def get_rule(db: Session, rule_id: uuid.UUID) -> tuple[GuidelineRule, Guideline]:
    r = db.get(GuidelineRule, rule_id)
    if r is None:
        raise NotFound("Aturan pedoman tidak ditemukan.")
    return r, db.get(Guideline, r.guideline_id)  # type: ignore[return-value]


def _invalid_value(rule_key: str, value: object) -> None:
    problem = check_rule_value(rule_key, value)
    if problem:
        raise AppError(f"Nilai aturan '{rule_key}' tidak valid: {problem}", code="invalid_rule_value",
                       status_code=422)


# --- pedoman ----------------------------------------------------------------------

def list_guidelines(db: Session, user_id: uuid.UUID) -> list[schemas.GuidelineSummary]:
    out = []
    counts: dict[uuid.UUID, Counter] = {}
    for gid, status, n in db.execute(select(GuidelineRule.guideline_id, GuidelineRule.status, func.count())
                                     .group_by(GuidelineRule.guideline_id, GuidelineRule.status)):
        counts.setdefault(gid, Counter())[status.value] = n
    open_issues = dict(db.execute(select(GuidelineIssue.guideline_id, func.count())
                                  .where(GuidelineIssue.status != IssueStatus.resolved)
                                  .group_by(GuidelineIssue.guideline_id)).all())
    visible = [g for g in db.scalars(select(Guideline).order_by(Guideline.code))
               if access.has_role(db, user_id, READERS, scope_of(g))]
    progress = authoring_progress(db, [g.id for g in visible])
    for g in visible:
        out.append(schemas.GuidelineSummary(**schemas.GuidelineOut.model_validate(g).model_dump(),
                                            rule_counts=dict(counts.get(g.id, {})),
                                            open_issues=open_issues.get(g.id, 0),
                                            progress=progress.get(g.id, schemas.AuthoringProgress())))
    return out


def authoring_progress(db: Session, guideline_ids: list[uuid.UUID]) -> dict[uuid.UUID, schemas.AuthoringProgress]:
    """Progres per pedoman dalam beberapa query berkelompok (bukan per pedoman)."""
    from uskcore.validate import registry

    from app.modules.guidelines.models import GuidelineSource
    from app.modules.templates.models import Template

    if not guideline_ids:
        return {}
    required = {k for k, spec in registry()["rules"].items() if spec.get("required")}
    out = {gid: schemas.AuthoringProgress(required_total=len(required)) for gid in guideline_ids}
    for gid, n in db.execute(select(GuidelineSource.guideline_id, func.count())
                             .where(GuidelineSource.guideline_id.in_(guideline_ids))
                             .group_by(GuidelineSource.guideline_id)):
        out[gid].source_count = n
    filled: dict[uuid.UUID, set[str]] = {}
    approved: dict[uuid.UUID, set[str]] = {}
    for gid, key, status in db.execute(select(GuidelineRule.guideline_id, GuidelineRule.rule_key, GuidelineRule.status)
                                       .where(GuidelineRule.guideline_id.in_(guideline_ids),
                                              GuidelineRule.rule_key.in_(required),
                                              GuidelineRule.status != RuleStatus.deprecated,
                                              GuidelineRule.candidate_value.is_not(None))):
        filled.setdefault(gid, set()).add(key)
        if status == RuleStatus.approved:
            approved.setdefault(gid, set()).add(key)
    for gid in guideline_ids:
        out[gid].required_filled = len(filled.get(gid, ()))
        out[gid].required_approved = len(approved.get(gid, ()))
    # Template yang memakai aturan pedoman ini: versi terbaru per template.
    rows = db.execute(select(GuidelineRule.guideline_id, Template.id, Template.name, TemplateVersion.id,
                             TemplateVersion.version, TemplateVersion.status, TemplateVersion.created_at)
                      .join(TemplateVersionRule, TemplateVersionRule.guideline_rule_id == GuidelineRule.id)
                      .join(TemplateVersion, TemplateVersion.id == TemplateVersionRule.template_version_id)
                      .join(Template, Template.id == TemplateVersion.template_id)
                      .where(GuidelineRule.guideline_id.in_(guideline_ids))
                      .distinct())
    latest: dict[tuple[uuid.UUID, uuid.UUID], tuple] = {}
    for gid, tid, name, vid, version, status, created in rows:
        cur = latest.get((gid, tid))
        if cur is None or created > cur[4]:
            latest[(gid, tid)] = (name, vid, version, status, created)
    for (gid, tid), (name, vid, version, status, _) in sorted(latest.items(), key=lambda kv: kv[1][0]):
        out[gid].templates.append(schemas.GuidelineTemplateRef(template_id=tid, name=name, version_id=vid,
                                                               version=version, status=status.value))
    return out


def create_guideline(db: Session, body: schemas.GuidelineIn, actor_id: uuid.UUID) -> Guideline:
    scope = access.Scope(body.scope_type, body.scope_id)
    access.validate_scope(db, scope)
    access.require_scope_role(db, actor_id, EDITORS, scope, "membuat pedoman")
    if db.scalar(select(Guideline).where(Guideline.code == body.code)):
        raise Conflict("Kode pedoman sudah dipakai.", code="duplicate_code")
    g = Guideline(**body.model_dump(), uploaded_by=actor_id)
    db.add(g)
    db.flush()
    record(db, action="guideline.created", entity_type="guideline", entity_id=g.id, actor_id=actor_id, code=g.code)
    return g


def update_guideline(db: Session, g: Guideline, body: schemas.GuidelinePatch, actor_id: uuid.UUID) -> Guideline:
    access.require_scope_role(db, actor_id, EDITORS, scope_of(g), "mengubah pedoman")
    changes = body.model_dump(exclude_unset=True)
    for k, v in changes.items():
        setattr(g, k, v)
    record(db, action="guideline.updated", entity_type="guideline", entity_id=g.id, actor_id=actor_id,
           fields=sorted(changes), status=g.status.value)
    return g


# --- aturan -------------------------------------------------------------------------

def list_rules(db: Session, g: Guideline, user_id: uuid.UUID, status: RuleStatus | None = None,
               rule_key: str | None = None) -> list[GuidelineRule]:
    access.require_scope_role(db, user_id, READERS, scope_of(g), "melihat aturan pedoman")
    stmt = select(GuidelineRule).where(GuidelineRule.guideline_id == g.id).order_by(GuidelineRule.code)
    if status:
        stmt = stmt.where(GuidelineRule.status == status)
    if rule_key:
        stmt = stmt.where(GuidelineRule.rule_key == rule_key)
    return list(db.scalars(stmt))


def _next_code(db: Session, g: Guideline) -> str:
    n = db.scalar(select(func.count()).select_from(GuidelineRule).where(GuidelineRule.guideline_id == g.id)) or 0
    while True:
        n += 1
        code = f"{g.code}-R{n:03d}"
        if not db.scalar(select(GuidelineRule.id).where(GuidelineRule.code == code)):
            return code


def create_rule(db: Session, g: Guideline, body: schemas.RuleIn, actor_id: uuid.UUID) -> GuidelineRule:
    access.require_scope_role(db, actor_id, EDITORS, scope_of(g), "menambah aturan pedoman")
    _invalid_value(body.rule_key, body.candidate_value)
    code = body.code or _next_code(db, g)
    if db.scalar(select(GuidelineRule.id).where(GuidelineRule.code == code)):
        raise Conflict(f"Kode aturan {code} sudah dipakai.", code="duplicate_code")
    r = GuidelineRule(guideline_id=g.id, code=code, rule_key=body.rule_key, candidate_value=body.candidate_value,
                      source_page=body.source_page, source_quote=body.source_quote,
                      extraction_method=body.extraction_method, confidence=body.confidence, note=body.note,
                      source_file_id=body.source_file_id,
                      status=RuleStatus.extracted if body.candidate_value is not None else RuleStatus.unknown,
                      created_by=actor_id)
    db.add(r)
    db.flush()
    record(db, action="guideline_rule.created", entity_type="guideline_rule", entity_id=r.id, actor_id=actor_id,
           code=r.code, rule_key=r.rule_key)
    return r


def _reset_review(r: GuidelineRule) -> None:
    r.verified_by = r.verified_at = r.approved_by = r.approved_at = None
    r.status = RuleStatus.extracted if r.candidate_value is not None else RuleStatus.unknown


def update_rule(db: Session, r: GuidelineRule, g: Guideline, body: schemas.RulePatch,
                actor_id: uuid.UUID) -> GuidelineRule:
    access.require_scope_role(db, actor_id, EDITORS, scope_of(g), "mengubah aturan pedoman")
    if r.status == RuleStatus.deprecated:
        raise Conflict("Aturan deprecated tidak dapat diubah; buat aturan baru.", code="rule_deprecated")
    changes = body.model_dump(include=body.model_fields_set)
    if "candidate_value" in changes:
        _invalid_value(r.rule_key, changes["candidate_value"])
    interpretation_changed = any(k in changes and changes[k] != getattr(r, k)
                                 for k in ("candidate_value", "source_page", "source_quote", "source_file_id"))
    for k, v in changes.items():
        setattr(r, k, v)
    if interpretation_changed:
        # Isi/sumber berubah -> verifikasi sebelumnya tidak berlaku lagi.
        _reset_review(r)
    db.flush()
    record(db, action="guideline_rule.updated", entity_type="guideline_rule", entity_id=r.id, actor_id=actor_id,
           fields=sorted(changes), review_reset=interpretation_changed)
    sync_draft_template_rules(db, r)
    return r


def decide_rule(db: Session, r: GuidelineRule, g: Guideline, body: schemas.RuleDecisionIn,
                actor_id: uuid.UUID) -> GuidelineRule:
    access.require_scope_role(db, actor_id, REVIEWERS, scope_of(g), "memverifikasi aturan pedoman")
    now = datetime.now(UTC)
    before = r.status
    if body.action in ("verify", "approve"):
        if r.candidate_value is None:
            raise Conflict("Aturan tanpa nilai tidak dapat diverifikasi.", code="rule_has_no_value")
        if r.status not in (RuleStatus.extracted, RuleStatus.verified) or (
                body.action == "verify" and r.status == RuleStatus.verified):
            raise Conflict(f"Tidak dapat {body.action} aturan berstatus {r.status.value}.", code="invalid_transition")
        if r.verified_by is None:
            r.verified_by, r.verified_at = actor_id, now
        if body.action == "approve":
            r.approved_by, r.approved_at = actor_id, now
        r.status = RuleStatus.approved if body.action == "approve" else RuleStatus.verified
    elif body.action == "reject":
        if r.status not in (RuleStatus.extracted, RuleStatus.verified, RuleStatus.approved):
            raise Conflict(f"Tidak dapat menolak aturan berstatus {r.status.value}.", code="invalid_transition")
        if not body.note:
            raise AppError("Alasan penolakan wajib diisi.", code="note_required", status_code=422)
        _reset_review(r)
    else:  # deprecate
        r.status = RuleStatus.deprecated
    if body.note:
        r.note = body.note if not r.note else f"{r.note}\n[{body.action}] {body.note}"
    db.flush()
    record(db, action=f"guideline_rule.{body.action}", entity_type="guideline_rule", entity_id=r.id,
           actor_id=actor_id, before=before.value, after=r.status.value, note=body.note)
    sync_draft_template_rules(db, r)
    return r


# Kutipan yang tidak ditemukan di PDF tidak ikut diproses massal: periksa satu per satu.
BULK_BLOCKING_QUOTE = {"not_found": "kutipan tidak ditemukan di PDF pedoman"}


def decide_rules_bulk(db: Session, g: Guideline, body: schemas.BulkDecisionIn,
                      actor_id: uuid.UUID) -> schemas.BulkDecisionOut:
    """Verifikasi/setujui semua aturan yang dapat diproses dalam satu transaksi. Setiap aturan tetap tercatat
    sendiri di log audit (lewat decide_rule), ditambah satu catatan ringkasan."""
    access.require_scope_role(db, actor_id, REVIEWERS, scope_of(g), "memverifikasi aturan pedoman")
    q = select(GuidelineRule).where(GuidelineRule.guideline_id == g.id).order_by(GuidelineRule.code)
    if body.rule_ids is not None:
        q = q.where(GuidelineRule.id.in_(body.rule_ids))
    wanted = {RuleStatus.extracted} if body.action == "verify" else {RuleStatus.extracted, RuleStatus.verified}
    processed, skipped = 0, []
    for r in db.scalars(q):
        if r.status not in wanted:
            continue  # sudah diproses, ditolak, atau deprecated: bukan target
        if r.candidate_value is None:
            skipped.append(schemas.BulkSkipped(code=r.code, reason="aturan belum punya nilai"))
        elif r.quote_check in BULK_BLOCKING_QUOTE:
            skipped.append(schemas.BulkSkipped(code=r.code, reason=BULK_BLOCKING_QUOTE[r.quote_check]))
        else:
            decide_rule(db, r, g, schemas.RuleDecisionIn(action=body.action, note=body.note), actor_id)
            processed += 1
    record(db, action=f"guideline.rules_bulk_{body.action}", entity_type="guideline", entity_id=g.id,
           actor_id=actor_id, processed=processed, skipped=[s.code for s in skipped],
           selected=None if body.rule_ids is None else len(body.rule_ids))
    return schemas.BulkDecisionOut(processed=processed, skipped=skipped)


def sync_draft_template_rules(db: Session, r: GuidelineRule) -> int:
    """Nilai & status baris template di versi DRAFT mengikuti aturan pedoman yang ditautnya.
    Versi in_review/published tidak disentuh (beku); publish memeriksa ulang kesesuaiannya."""
    drafts = select(TemplateVersion.id).where(TemplateVersion.status == VersionStatus.draft)
    res = db.execute(update(TemplateVersionRule)
                     .where(TemplateVersionRule.guideline_rule_id == r.id,
                            TemplateVersionRule.template_version_id.in_(drafts))
                     .values(value=r.candidate_value, status=r.status)
                     .execution_options(synchronize_session=False))
    return res.rowcount or 0


# --- isu ------------------------------------------------------------------------------

def list_issues(db: Session, g: Guideline, user_id: uuid.UUID) -> list[GuidelineIssue]:
    access.require_scope_role(db, user_id, READERS, scope_of(g), "melihat isu pedoman")
    return list(db.scalars(select(GuidelineIssue).where(GuidelineIssue.guideline_id == g.id)
                           .order_by(func.length(GuidelineIssue.code), GuidelineIssue.code)))


def create_issue(db: Session, g: Guideline, body: schemas.IssueIn, actor_id: uuid.UUID) -> GuidelineIssue:
    access.require_scope_role(db, actor_id, READERS, scope_of(g), "mencatat isu pedoman")
    if db.scalar(select(GuidelineIssue.id).where(GuidelineIssue.guideline_id == g.id,
                                                 GuidelineIssue.code == body.code)):
        raise Conflict("Kode isu sudah dipakai di pedoman ini.", code="duplicate_code")
    issue = GuidelineIssue(guideline_id=g.id, **body.model_dump(), status=IssueStatus.open)
    db.add(issue)
    db.flush()
    record(db, action="guideline_issue.created", entity_type="guideline_issue", entity_id=issue.id,
           actor_id=actor_id, code=issue.code)
    return issue


def decide_issue(db: Session, issue_id: uuid.UUID, body: schemas.IssueDecisionIn,
                 actor_id: uuid.UUID) -> GuidelineIssue:
    issue = db.get(GuidelineIssue, issue_id)
    if issue is None:
        raise NotFound("Isu pedoman tidak ditemukan.")
    g = get_guideline(db, issue.guideline_id)
    access.require_scope_role(db, actor_id, READERS, scope_of(g), "memutuskan isu pedoman")
    issue.decision, issue.status = body.decision, IssueStatus(body.status)
    issue.decided_by, issue.decided_at = actor_id, datetime.now(UTC)
    record(db, action="guideline_issue.decided", entity_type="guideline_issue", entity_id=issue.id,
           actor_id=actor_id, status=body.status)
    return issue
