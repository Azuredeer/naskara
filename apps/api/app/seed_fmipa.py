"""Seed pedoman FMIPA USK 2024 + template draft Laporan TA empiris (idempoten).

Aturan pedoman dibentuk dari template draft di template-library sehingga provenance hanya ditulis
di satu tempat (poc/scripts/build_fmipa_template.py). Status semua aturan: extracted.
"""

import json
from datetime import UTC, date, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import ExtractionMethod, GuidelineStatus, IssueStatus, RuleStatus, ScopeType
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.org.models import Faculty, University
from app.modules.templates.models import Template, TemplateVersion
from app.modules.templates.schemas import ImportIn
from app.modules.templates.service import import_snapshot

REPO_ROOT = Path(__file__).resolve().parents[3]
SEED_FILE = Path(__file__).resolve().parent.parent / "seed" / "fmipa-usk-2024" / "guideline.json"


def _date(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None


def seed_fmipa(db: Session, seed_file: Path = SEED_FILE) -> list[str]:
    data = json.loads(seed_file.read_text(encoding="utf-8"))
    log: list[str] = []
    uni = db.scalar(select(University).where(University.code == data["university_code"]))
    fac = uni and db.scalar(select(Faculty).where(Faculty.university_id == uni.id,
                                                  Faculty.code == data["faculty_code"]))
    if not fac:
        raise RuntimeError("Fakultas belum ada. Jalankan `python -m app.cli seed-org` terlebih dahulu.")

    meta = data["guideline"]
    g = db.scalar(select(Guideline).where(Guideline.code == meta["code"]))
    if g is None:
        g = Guideline(scope_type=ScopeType.faculty, scope_id=fac.id, code=meta["code"], title=meta["title"],
                      issuer=meta["issuer"], document_number=meta["document_number"],
                      issued_on=_date(meta["issued_on"]), effective_from=_date(meta["effective_from"]),
                      page_count=meta["page_count"], printed_page_offset=meta["printed_page_offset"],
                      notes=meta["notes"], status=GuidelineStatus(meta.get("status", "draft")))
        db.add(g)
        db.flush()
        log.append(f"pedoman {g.code}")

    snapshot = json.loads((REPO_ROOT / data["template_file"]).read_text(encoding="utf-8"))
    existing = set(db.scalars(select(GuidelineRule.code).where(GuidelineRule.guideline_id == g.id)))
    new_rules = 0
    for key, rule in sorted(snapshot["rules"].items(), key=lambda kv: kv[1]["source"]["guideline_rule_id"]):
        src = rule["source"]
        if src["guideline_rule_id"] in existing:
            continue
        # Template boleh menyimpang dengan alasan tercatat; pedoman tetap memakai nilai resminya.
        official = rule["value"]
        if src.get("override_reason"):
            official = data.get("official_values", {}).get(key, rule["value"])
        db.add(GuidelineRule(guideline_id=g.id, code=src["guideline_rule_id"], rule_key=key,
                             candidate_value=official, source_page=src.get("page"), source_quote=src.get("quote"),
                             extraction_method=ExtractionMethod.ai_assisted,
                             status=RuleStatus.extracted if rule["value"] is not None else RuleStatus.unknown,
                             note=src.get("note")))
        new_rules += 1
    db.flush()
    if new_rules:
        log.append(f"{new_rules} aturan pedoman")

    codes = set(db.scalars(select(GuidelineIssue.code).where(GuidelineIssue.guideline_id == g.id)))
    now = datetime.now(UTC)
    added = 0
    for issue in data["issues"]:
        if issue["code"] in codes:
            continue
        db.add(GuidelineIssue(guideline_id=g.id, code=issue["code"], description=issue["description"],
                              pages=issue["pages"], location=issue["location"],
                              proposed_resolution=issue["proposed_resolution"], decision=data["issues_decision"],
                              status=IssueStatus.provisional, decided_at=now))
        added += 1
    db.flush()
    if added:
        log.append(f"{added} isu pedoman")

    tmeta = snapshot["template"]
    t = db.scalar(select(Template).where(Template.code == tmeta["code"]))
    has_version = t is not None and db.scalar(select(TemplateVersion.id).where(
        TemplateVersion.template_id == t.id, TemplateVersion.version == tmeta["version"]))
    if not has_version:
        import_snapshot(db, ImportIn(scope_type=ScopeType.faculty, scope_id=fac.id, snapshot=snapshot), None)
        log.append(f"template {tmeta['code']}@{tmeta['version']} (draft)")
    return log
