"""Resolusi inheritance (ADR-005), dijalankan sekali saat publish lalu dibekukan.

Induk = versi template base yang sudah published (snapshot hasil resolusinya sendiri).
Urutan: induk diterapkan dari priority terkecil ke terbesar (yang belakangan menimpa), lalu rule anak.
Rule anak yang menimpa nilai induk yang BERBEDA wajib menyertakan `override_reason`.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Parent:
    ref: str            # mis. "USK-BASE@1.0.0"; dicatat sebagai source.inherited_from
    priority: int
    snapshot: dict      # snapshot published induk


@dataclass
class ChildRule:
    rule: dict                       # {value, status, source}
    override_reason: str | None = None


@dataclass
class Resolution:
    rules: dict[str, dict] = field(default_factory=dict)
    structure: list[dict] | None = None
    trace: dict[str, dict[str, Any]] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


def resolve(child_rules: dict[str, ChildRule], child_structure: list[dict] | None,
            parents: list[Parent]) -> Resolution:
    out = Resolution()
    for p in sorted(parents, key=lambda p: p.priority):
        for key, rule in p.snapshot["rules"].items():
            src = dict(rule.get("source") or {})
            origin = src.get("inherited_from") or p.ref
            src["inherited_from"] = origin
            out.rules[key] = {**rule, "source": src}
            out.trace[key] = {"from": p.ref, "origin": origin}
        if out.structure is None:
            out.structure = p.snapshot["structure"]

    for key, cr in child_rules.items():
        inherited = out.rules.get(key)
        if inherited is not None and inherited["value"] != cr.rule["value"] and not cr.override_reason:
            out.errors.append(f"Rule '{key}' menimpa nilai dari {out.trace[key]['from']} tanpa alasan override")
        out.rules[key] = cr.rule
        out.trace[key] = {"from": "self", **({"overrides": out.trace[key]["from"],
                                               "override_reason": cr.override_reason}
                                              if inherited is not None else {})}

    if child_structure:
        out.structure = child_structure
    if not out.structure:
        out.errors.append("Struktur dokumen kosong dan tidak ada induk yang menyediakannya")
    out.rules = dict(sorted(out.rules.items()))
    return out
