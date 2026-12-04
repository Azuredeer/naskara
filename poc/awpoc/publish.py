"""Gating publikasi template (ADR-004).

Template boleh dirender dengan nilai DUMMY untuk pengembangan, tetapi hanya
boleh dipublikasikan jika setiap rule wajib bernilai, berstatus `approved`,
dan memiliki sumber pedoman.
"""

from __future__ import annotations

from .validate import registry, validate_template


def publish_blockers(template: dict, environment: str = "production") -> list[str]:
    problems = list(validate_template(template).errors)
    if template["template"]["is_dummy"] and environment == "production":
        problems.append("Template DUMMY tidak boleh dipublikasikan di production")

    reg = registry()
    for key, spec in sorted(reg["rules"].items()):
        rule = template["rules"].get(key)
        if not spec.get("required"):
            continue
        if rule is None or rule["value"] is None:
            problems.append(f"Rule wajib '{key}' belum memiliki nilai (unknown)")
            continue
        if rule["status"] != "approved":
            problems.append(f"Rule '{key}' berstatus '{rule['status']}', harus 'approved'")
        src = rule.get("source") or {}
        if not (src.get("guideline_rule_id") or src.get("inherited_from")):
            problems.append(f"Rule '{key}' tidak memiliki sumber pedoman (provenance)")
    return problems
