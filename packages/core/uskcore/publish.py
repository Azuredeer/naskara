"""Gating publikasi (ADR-004): setiap rule wajib bernilai, berstatus approved, dan bersumber."""

from uskcore.validate import registry, validate_template


def publish_blockers(snapshot: dict, environment: str = "production") -> list[str]:
    problems = list(validate_template(snapshot).errors)
    if snapshot["template"]["is_dummy"] and environment == "production":
        problems.append("Template DUMMY tidak boleh dipublikasikan di production")

    for key, spec in sorted(registry()["rules"].items()):
        if not spec.get("required"):
            continue
        rule = snapshot["rules"].get(key)
        if rule is None or rule["value"] is None:
            problems.append(f"Rule wajib '{key}' belum memiliki nilai (unknown)")
            continue
        if rule["status"] != "approved":
            problems.append(f"Rule '{key}' berstatus '{rule['status']}', harus 'approved'")
        src = rule.get("source") or {}
        if not (src.get("guideline_rule_id") or src.get("inherited_from")):
            problems.append(f"Rule '{key}' tidak memiliki sumber pedoman (provenance)")

    # Rule opsional yang diisi tetap harus approved dan bersumber, agar tidak ada nilai tanpa dasar.
    for key, rule in sorted(snapshot["rules"].items()):
        spec = registry()["rules"].get(key, {})
        if spec.get("required") or rule["value"] is None:
            continue
        src = rule.get("source") or {}
        if rule["status"] != "approved":
            problems.append(f"Rule opsional '{key}' berstatus '{rule['status']}', harus 'approved' atau dikosongkan")
        elif not (src.get("guideline_rule_id") or src.get("inherited_from")):
            problems.append(f"Rule opsional '{key}' tidak memiliki sumber pedoman (provenance)")

    # Aturan pada pilihan format diperlakukan sama: setiap nilai yang dapat dipilih mahasiswa harus berdasar.
    for opt in snapshot.get("options") or []:
        for c in opt["choices"]:
            for key, rule in sorted((c.get("rules") or {}).items()):
                where = f"Pilihan format '{opt['key']}={c['value']}': rule '{key}'"
                src = rule.get("source") or {}
                if rule["value"] is not None and rule["status"] != "approved":
                    problems.append(f"{where} berstatus '{rule['status']}', harus 'approved'")
                elif not (src.get("guideline_rule_id") or src.get("inherited_from")):
                    problems.append(f"{where} tidak memiliki sumber pedoman (provenance)")
    return problems
