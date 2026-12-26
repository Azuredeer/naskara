"""Validasi snapshot template agar dapat DIRENDER. Syarat publikasi ada di publish.py."""

import json
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from uskcore.options import each_variant, option_problems
from uskcore.paths import layout_pack_dir, schema_dir


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    # Sama dengan errors+warnings, ditambah lokasi (section/node) agar editor dapat menyorot bagiannya.
    issues: list[dict[str, Any]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def _issue(self, severity: str, msg: str, section_id: str | None, node_id: str | None) -> None:
        self.issues.append({"severity": severity, "message": msg, "section_id": section_id, "node_id": node_id})

    def add(self, msg: str, *, section_id: str | None = None, node_id: str | None = None) -> None:
        self.errors.append(msg)
        self._issue("error", msg, section_id, node_id)

    def warn(self, msg: str, *, section_id: str | None = None, node_id: str | None = None) -> None:
        self.warnings.append(msg)
        self._issue("warning", msg, section_id, node_id)


@cache
def _load(path: str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def registry() -> dict:
    return _load(str(schema_dir() / "rule-registry.json"))


def registry_version() -> str:
    return registry()["registry_version"]


def template_schema_version() -> str:
    return _load(str(schema_dir() / "template.schema.json"))["properties"]["schema_version"]["const"]


def layout_pack_manifest(name: str) -> dict | None:
    path = layout_pack_dir() / name / "pack.json"
    return _load(str(path)) if path.is_file() else None


@cache
def _validator() -> Draft202012Validator:
    return Draft202012Validator(_load(str(schema_dir() / "template.schema.json")), format_checker=FormatChecker())


def schema_errors(snapshot: Any) -> list[str]:
    out = []
    for err in sorted(_validator().iter_errors(snapshot), key=lambda e: list(e.absolute_path)):
        loc = "/".join(str(p) for p in err.absolute_path) or "(root)"
        out.append(f"{loc}: {err.message[:300]}")
    return out


_PT_PER = {"pt": 1.0, "cm": 72.27 / 2.54, "mm": 72.27 / 25.4}


def to_unit(length: dict, unit: str) -> float:
    return length["amount"] * _PT_PER[length["unit"]] / _PT_PER[unit]


def check_rule_value(key: str, value: Any) -> str | None:
    """Masalah nilai terhadap rule registry, atau None bila sah. `value=None` (unknown) selalu sah."""
    reg = registry()
    spec = reg["rules"].get(key)
    if spec is None:
        return f"rule '{key}' tidak terdaftar di rule registry"
    if value is None:
        return None
    t = spec["type"]
    if t == "enum":
        allowed = list(reg["catalog"][spec["catalog"]]) if "catalog" in spec else spec["values"]
        if value not in allowed:
            return f"nilai {value!r} tidak ada dalam {allowed}"
    elif t == "length":
        if (not isinstance(value, dict) or value.get("unit") not in spec["units"]
                or isinstance(value.get("amount"), bool) or not isinstance(value.get("amount"), int | float)):
            return f"harus panjang dengan satuan {spec['units']}"
        amount = to_unit(value, spec["range_unit"])
        if not spec.get("min", float("-inf")) <= amount <= spec.get("max", float("inf")):
            return (f"nilai {value['amount']}{value['unit']} di luar rentang "
                    f"{spec.get('min')}–{spec.get('max')} {spec['range_unit']}")
    elif t in ("number", "integer", "spasi"):
        if isinstance(value, bool) or not isinstance(value, int | float):
            return "harus angka"
        if t == "integer" and not isinstance(value, int):
            return "harus bilangan bulat"
        if not spec.get("min", float("-inf")) <= value <= spec.get("max", float("inf")):
            return f"nilai {value} di luar rentang {spec.get('min')}–{spec.get('max')}"
    elif t == "string":
        if not isinstance(value, str) or not value.strip():
            return "harus teks tidak kosong"
        if len(value) > spec.get("max_length", 10_000):
            return "teks terlalu panjang"
    elif t == "boolean":
        if not isinstance(value, bool):
            return "harus boolean"
    else:  # pragma: no cover - registry rusak
        return f"tipe registry tidak dikenal: {t}"
    return None


def validate_template(snapshot: dict) -> ValidationReport:
    report = ValidationReport()
    for e in schema_errors(snapshot):
        report.add(f"template: {e}")
    if not report.ok:
        return report
    _validate_core(snapshot, report, "template")

    # Pilihan format: definisinya, lalu setiap template hasil pilihan harus tetap dapat dirender.
    for problem in option_problems(snapshot):
        report.add(f"template: {problem}")
    if report.ok:
        for label, variant in each_variant(snapshot):
            sub = ValidationReport()
            for e in schema_errors(variant):
                sub.add(f"template (pilihan {label}): {e}")
            _validate_core(variant, sub, f"template (pilihan {label})")
            for e in sub.errors:
                if e not in report.errors:
                    report.add(e)
    return report


def _validate_core(snapshot: dict, report: ValidationReport, where: str) -> None:
    for key, rule in snapshot["rules"].items():
        problem = check_rule_value(key, rule["value"])
        if problem:
            report.add(f"{where}: rule '{key}': {problem}")

    lp = snapshot["template"]["layout_pack"]
    pack = layout_pack_manifest(lp["name"])
    if pack is None:
        report.add(f"{where}: layout pack '{lp['name']}' tidak ditemukan")
    else:
        # Versi lama yang dijamin keluarannya sama (compatible_versions) tetap sah: template terbit tidak berubah.
        if lp["version"] != pack["version"] and lp["version"] not in pack.get("compatible_versions", []):
            report.add(f"{where}: versi layout pack {lp['version']} tidak cocok (tersedia {pack['version']})")
        needed = list(pack["required_rules"])
        sources = {s.get("source") for s in snapshot["structure"]}
        for source, keys in pack.get("conditional_rules", {}).items():
            if source in sources:
                needed += keys
        for key in needed:
            rule = snapshot["rules"].get(key)
            if rule is None or rule["value"] is None:
                report.add(f"{where}: rule '{key}' wajib diisi untuk layout pack '{lp['name']}' "
                           "(nilai belum diketahui)")

    keys = [s["key"] for s in snapshot["structure"]]
    dupes = sorted({k for k in keys if keys.count(k) > 1})
    if dupes:
        report.add(f"{where}: key structure duplikat: {', '.join(dupes)}")
