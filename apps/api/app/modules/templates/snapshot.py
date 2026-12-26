"""Konversi antara baris DB dan snapshot `template.schema.json` (kontrak renderer).

- build_own_snapshot: snapshot dari isi versi itu sendiri (tanpa induk).
- build_snapshot: snapshot hasil resolusi inheritance (dipakai check, export, dan publish).
"""

import copy
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session
from uskcore.resolve import ChildRule, Parent, Resolution, resolve

from app.modules.access.service import Scope, scope_names
from app.modules.guidelines.models import Guideline, GuidelineRule
from app.modules.org.models import DocumentType
from app.modules.templates.models import Template, TemplateVersion, TemplateVersionExtends, TemplateVersionRule


@dataclass
class Built:
    snapshot: dict[str, Any]
    trace: dict[str, Any]
    errors: list[str] = field(default_factory=list)


def version_ref(t: Template, v: TemplateVersion) -> str:
    return f"{t.code}@{v.version}"


def rule_rows(db: Session, v: TemplateVersion) -> list[tuple[TemplateVersionRule, GuidelineRule | None]]:
    stmt = (select(TemplateVersionRule, GuidelineRule)
            .outerjoin(GuidelineRule, GuidelineRule.id == TemplateVersionRule.guideline_rule_id)
            .where(TemplateVersionRule.template_version_id == v.id)
            .order_by(TemplateVersionRule.rule_key))
    return [(r, g) for r, g in db.execute(stmt).all()]


def rule_json(row: TemplateVersionRule, gr: GuidelineRule | None) -> dict[str, Any]:
    if gr is None:
        return {"value": row.value, "status": row.status.value, "source": None}
    source = {"guideline_rule_id": gr.code, "page": gr.source_page, "quote": gr.source_quote,
              "inherited_from": None, "note": row.note if row.note is not None else gr.note}
    if row.override_reason:
        source["override_reason"] = row.override_reason
    return {"value": row.value, "status": row.status.value, "source": source}


def _guideline_info(db: Session, rows: list[tuple[TemplateVersionRule, GuidelineRule | None]]) -> dict | None:
    ids = {gr.guideline_id for _, gr in rows if gr is not None}
    if len(ids) != 1:
        return None
    g = db.get(Guideline, ids.pop())
    assert g is not None
    return {"id": g.code, "title": g.title, "issued": g.issued_on.isoformat() if g.issued_on else None,
            "scope": g.scope_type.value}


def template_meta(db: Session, t: Template, v: TemplateVersion, guideline: dict | None) -> dict[str, Any]:
    names = scope_names(db, Scope(t.scope_type, t.scope_id))
    dt = db.get(DocumentType, t.document_type_id)
    meta: dict[str, Any] = {"code": t.code, "name": t.name, **names, "document_type": dt.code if dt else None,
                            "version": v.version, "status": v.status.value, "is_dummy": v.is_dummy,
                            "layout_pack": {"name": v.layout_pack_name, "version": v.layout_pack_version}}
    if t.variant is not None:
        meta["variant"] = t.variant
    if guideline is not None:
        meta["guideline"] = guideline
    return meta


def parents_of(db: Session, v: TemplateVersion) -> list[tuple[TemplateVersionExtends, TemplateVersion, Template]]:
    stmt = (select(TemplateVersionExtends, TemplateVersion, Template)
            .join(TemplateVersion, TemplateVersion.id == TemplateVersionExtends.parent_version_id)
            .join(Template, Template.id == TemplateVersion.template_id)
            .where(TemplateVersionExtends.child_version_id == v.id)
            .order_by(TemplateVersionExtends.priority))
    return [tuple(x) for x in db.execute(stmt).all()]  # type: ignore[misc]


def build_snapshot(db: Session, v: TemplateVersion) -> Built:
    """Snapshot terkini sebuah versi. Versi yang pernah terbit mengembalikan snapshot beku apa adanya
    (sama byte dengan content_hash), walau statusnya kini archived."""
    if v.resolved_config_json is not None:
        return Built(v.resolved_config_json, v.resolution_trace_json or {})

    t = db.get(Template, v.template_id)
    assert t is not None
    rows = rule_rows(db, v)
    parents, errors = [], []
    for ext, pv, pt in parents_of(db, v):
        if pv.resolved_config_json is None:
            errors.append(f"Induk {version_ref(pt, pv)} belum published")
            continue
        parents.append(Parent(version_ref(pt, pv), ext.priority, pv.resolved_config_json))
    child = {row.rule_key: ChildRule(rule_json(row, gr), row.override_reason) for row, gr in rows}
    res: Resolution = resolve(child, v.structure_json, parents)
    snap = {"schema_version": v.schema_version,
            "template": template_meta(db, t, v, _guideline_info(db, rows)),
            "rules": res.rules,
            "structure": res.structure or []}
    if v.format_options_json:
        snap["options"], option_errors = options_json(db, v.format_options_json, is_dummy=v.is_dummy)
        errors += option_errors
    return Built(snap, {"parents": [p.ref for p in sorted(parents, key=lambda p: p.priority)], "rules": res.trace},
                 errors + res.errors)


def options_json(db: Session, options: list[dict[str, Any]], *,
                 is_dummy: bool) -> tuple[list[dict[str, Any]], list[str]]:
    """Pilihan format dengan status, halaman, dan kutipan setiap aturannya diambil dari aturan pedoman terkini,
    sama seperti rule biasa: pilihan baru dapat terbit setelah aturan yang dirujuknya disetujui."""
    out, errors = copy.deepcopy(options), []
    for opt in out:
        for c in opt["choices"]:
            for key, rule in (c.get("rules") or {}).items():
                where = f"pilihan {opt['key']}={c['value']}, rule {key}"
                src = rule.get("source") or {}
                code = src.get("guideline_rule_id")
                if not code:
                    if rule["value"] is None:
                        rule["status"] = "unknown"
                    elif is_dummy:
                        rule["status"] = "dummy"
                    else:
                        errors.append(f"{where}: nilai tanpa sumber pedoman hanya diizinkan pada template DUMMY")
                    continue
                gr = find_guideline_rule(db, code)
                if gr is None:
                    errors.append(f"{where}: aturan pedoman {code} tidak ditemukan")
                    continue
                if gr.rule_key != key:
                    errors.append(f"{where}: aturan pedoman {code} adalah untuk '{gr.rule_key}'")
                    continue
                if gr.candidate_value != rule["value"] and not (src.get("override_reason") or "").strip():
                    errors.append(f"{where}: nilai {rule['value']!r} berbeda dari aturan pedoman {code} "
                                  f"({gr.candidate_value!r}); sertakan override_reason bila disengaja")
                    continue
                rule["status"] = gr.status.value
                rule["source"] = {**src, "page": gr.source_page, "quote": gr.source_quote}
    return out, errors


def find_guideline_rule(db: Session, code: str) -> GuidelineRule | None:
    return db.scalar(select(GuidelineRule).where(GuidelineRule.code == code))


def rows_from_snapshot_rules(db: Session, version_id: uuid.UUID, rules: dict[str, dict], *,
                             is_dummy: bool) -> tuple[list[TemplateVersionRule], list[str]]:
    """Baris template_version_rules dari bagian `rules` snapshot. Nilai yang bersumber harus sama persis
    dengan nilai aturan pedoman yang dirujuk; status selalu diambil dari aturan pedoman."""
    rows, errors = [], []
    for key, rule in sorted(rules.items()):
        src = rule.get("source") or {}
        if src.get("inherited_from"):
            continue  # berasal dari induk, bukan milik versi ini
        code = src.get("guideline_rule_id")
        if code:
            gr = find_guideline_rule(db, code)
            if gr is None:
                errors.append(f"{key}: aturan pedoman {code} tidak ditemukan")
                continue
            if gr.rule_key != key:
                errors.append(f"{key}: aturan pedoman {code} adalah untuk '{gr.rule_key}'")
                continue
            reason = (src.get("override_reason") or "").strip() or None
            if gr.candidate_value != rule["value"] and not reason:
                errors.append(f"{key}: nilai {rule['value']!r} berbeda dari aturan pedoman {code} "
                              f"({gr.candidate_value!r}); sertakan override_reason bila disengaja")
                continue
            note = src.get("note")
            # Nilai menyimpang dari pedoman hanya bila alasannya tercatat (override_reason) dan tetap merujuk aturan.
            rows.append(TemplateVersionRule(template_version_id=version_id, rule_key=key,
                                            value=rule["value"] if reason else gr.candidate_value,
                                            status=gr.status, guideline_rule_id=gr.id,
                                            note=None if note == gr.note else note, override_reason=reason))
        elif rule["value"] is None:
            rows.append(TemplateVersionRule(template_version_id=version_id, rule_key=key, value=None,
                                            status="unknown"))
        elif is_dummy:
            rows.append(TemplateVersionRule(template_version_id=version_id, rule_key=key, value=rule["value"],
                                            status="dummy"))
        else:
            errors.append(f"{key}: nilai tanpa sumber pedoman hanya diizinkan pada template DUMMY")
    return rows, errors
