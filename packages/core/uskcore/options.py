"""Pilihan format dokumen: template menyediakan beberapa pilihan (mis. format prodi, gaya rujukan) yang dipilih
mahasiswa di data dokumen (`metadata.format_options`).

Setiap pilihan hanya boleh menimpa aturan, menghilangkan bagian, atau mengganti parameter bagian yang ditetapkan di
template; pilihan itu ikut ditinjau dan disetujui bersama template. Pilihan diterapkan berurutan (yang belakangan
menimpa), sebelum validasi dan render, sehingga renderer, validator, dan preview melihat template yang sama.
"""

import copy
from typing import Any


def options_of(template: dict) -> list[dict]:
    return template.get("options") or []


def chosen(template: dict, document: dict | None) -> dict[str, str]:
    """Value pilihan yang berlaku per key: pilihan dokumen bila sah, selain itu default template."""
    picked = ((document or {}).get("metadata") or {}).get("format_options") or {}
    out = {}
    for opt in options_of(template):
        values = {c["value"] for c in opt["choices"]}
        value = picked.get(opt["key"])
        out[opt["key"]] = value if value in values else opt["default"]
    return out


def unknown_choices(template: dict, document: dict) -> list[str]:
    """Pilihan dokumen yang tidak dikenal template (mis. setelah template diganti); dipakai sebagai peringatan."""
    picked = (document.get("metadata") or {}).get("format_options") or {}
    opts = {o["key"]: {c["value"] for c in o["choices"]} for o in options_of(template)}
    return [f"{k}={v}" for k, v in sorted(picked.items()) if k not in opts or v not in opts[k]]


def apply_choice(template: dict, choice: dict) -> None:
    """Terapkan satu pilihan pada template (in place)."""
    for key, rule in (choice.get("rules") or {}).items():
        template["rules"][key] = copy.deepcopy(rule)
    if choice.get("structure"):
        template["structure"] = copy.deepcopy(choice["structure"])
    omit = set(choice.get("omit") or [])
    if omit:
        template["structure"] = [s for s in template["structure"] if s["key"] not in omit]
    for key, params in (choice.get("params") or {}).items():
        for item in template["structure"]:
            if item["key"] == key:
                item["params"] = {**(item.get("params") or {}), **copy.deepcopy(params)}


def apply_options(template: dict, document: dict | None) -> dict:
    """Template dengan pilihan dokumen diterapkan. Template tanpa pilihan dikembalikan apa adanya (tanpa salinan)."""
    opts = options_of(template)
    if not opts:
        return template
    out = copy.deepcopy(template)
    values = chosen(template, document)
    for opt in opts:
        choice = next(c for c in opt["choices"] if c["value"] == values[opt["key"]])
        apply_choice(out, choice)
    out["rules"] = dict(sorted(out["rules"].items()))
    return out


def option_problems(template: dict) -> list[str]:
    """Kesalahan definisi pilihan (di luar skema): key unik, default ada, aturan/bagian yang dirujuk ada."""
    problems: list[str] = []
    keys = [o["key"] for o in options_of(template)]
    for dup in sorted({k for k in keys if keys.count(k) > 1}):
        problems.append(f"pilihan format '{dup}' duplikat")
    base_keys = {s["key"] for s in template["structure"]}
    for opt in options_of(template):
        values = [c["value"] for c in opt["choices"]]
        if opt["default"] not in values:
            problems.append(f"pilihan format '{opt['key']}': default '{opt['default']}' tidak ada di daftar pilihan")
        for dup in sorted({v for v in values if values.count(v) > 1}):
            problems.append(f"pilihan format '{opt['key']}': value '{dup}' duplikat")
        for c in opt["choices"]:
            where = f"pilihan format '{opt['key']}={c['value']}'"
            structure_keys = {s["key"] for s in c["structure"]} if c.get("structure") else base_keys
            for key in c.get("omit") or []:
                if key not in structure_keys:
                    problems.append(f"{where}: bagian '{key}' tidak ada di structure")
            for key in c.get("params") or {}:
                if key not in structure_keys:
                    problems.append(f"{where}: parameter untuk bagian '{key}' yang tidak ada di structure")
    return problems


def each_variant(template: dict) -> Any:
    """Setiap kombinasi satu pilihan non-default (pilihan lain default): untuk memeriksa template hasil pilihan."""
    for opt in options_of(template):
        for c in opt["choices"]:
            yield f"{opt['key']}={c['value']}", apply_options(
                template, {"metadata": {"format_options": {opt["key"]: c["value"]}}})


def for_document(template: dict, document: dict) -> tuple[dict, dict, list[dict]]:
    """Template dan dokumen sesuai pilihan format dokumen. Bagian dokumen yang tidak dipakai pilihan terpilih
    (structure-nya dihilangkan) dikeluarkan dari dokumen dan dikembalikan sebagai daftar tersendiri: isinya tetap
    tersimpan, hanya tidak divalidasi dan tidak dicetak."""
    applied = apply_options(template, document)
    if applied is template:
        return template, document, []
    keys = {s["key"] for s in applied["structure"]}
    base = {s["key"] for s in template["structure"]}
    dropped = [s for s in document.get("sections", []) if s.get("section_key") in base - keys]
    if not dropped:
        return applied, document, []
    kept = {**document, "sections": [s for s in document["sections"] if s not in dropped]}
    return applied, kept, dropped
