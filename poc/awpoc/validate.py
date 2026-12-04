"""Validasi dokumen, template, dan referensi.

Dua lapis:
1. JSON Schema (packages/schemas) — bentuk data.
2. Pemeriksaan semantik di kode — hal yang tidak bisa diekspresikan JSON Schema
   (rule cocok dengan registry, section sesuai structure, ID unik, target
   cross-ref ada, sitasi ada, aset ada, persamaan aman).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

from jsonschema import Draft202012Validator, FormatChecker

from . import LAYOUT_PACK_DIR, SCHEMA_DIR
from .mathguard import MathError, check_math


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)  # tidak memblokir render

    @property
    def ok(self) -> bool:
        return not self.errors

    def add(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


class ValidationFailed(ValueError):
    def __init__(self, errors: list[str]):
        super().__init__("\n".join(errors))
        self.errors = errors


@lru_cache(maxsize=None)
def load_json_file(path: str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _schema_validator(name: str) -> Draft202012Validator:
    schema = load_json_file(str(SCHEMA_DIR / name))
    return Draft202012Validator(schema, format_checker=FormatChecker())


def registry() -> dict:
    return load_json_file(str(SCHEMA_DIR / "rule-registry.json"))


def layout_pack_manifest(name: str) -> dict:
    path = LAYOUT_PACK_DIR / name / "pack.json"
    if not path.is_file():
        raise ValidationFailed([f"Layout pack '{name}' tidak ditemukan"])
    return load_json_file(str(path))


def _schema_errors(name: str, data: Any, label: str, report: ValidationReport) -> None:
    for err in sorted(_schema_validator(name).iter_errors(data), key=lambda e: list(e.absolute_path)):
        loc = "/".join(str(p) for p in err.absolute_path) or "(root)"
        report.add(f"{label}: {loc}: {err.message[:300]}")


# ---------------------------------------------------------------------------
# Template
# ---------------------------------------------------------------------------

_PT_PER = {"pt": 1.0, "cm": 72.27 / 2.54, "mm": 72.27 / 25.4}


def to_unit(length: dict, unit: str) -> float:
    return length["amount"] * _PT_PER[length["unit"]] / _PT_PER[unit]


def _check_rule_value(key: str, spec: dict, value: Any, reg: dict) -> str | None:
    t = spec["type"]
    if t == "enum":
        allowed = list(reg["catalog"][spec["catalog"]]) if "catalog" in spec else spec["values"]
        if value not in allowed:
            return f"nilai {value!r} tidak ada dalam {allowed}"
    elif t == "length":
        if not isinstance(value, dict) or value.get("unit") not in spec["units"]:
            return f"harus panjang dengan satuan {spec['units']}"
        amount = to_unit(value, spec["range_unit"])
        if not spec.get("min", float("-inf")) <= amount <= spec.get("max", float("inf")):
            return (f"nilai {value['amount']}{value['unit']} di luar rentang "
                    f"{spec.get('min')}–{spec.get('max')} {spec['range_unit']}")
    elif t in ("number", "integer", "spasi"):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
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


def validate_template(template: dict) -> ValidationReport:
    """Validasi template agar dapat DIRENDER (bukan agar dapat dipublikasikan; lihat publish.py)."""
    report = ValidationReport()
    _schema_errors("template.schema.json", template, "template", report)
    if not report.ok:
        return report

    reg = registry()
    for key, rule in template["rules"].items():
        spec = reg["rules"].get(key)
        if spec is None:
            report.add(f"template: rule '{key}' tidak terdaftar di rule registry")
            continue
        if rule["value"] is None:
            continue
        problem = _check_rule_value(key, spec, rule["value"], reg)
        if problem:
            report.add(f"template: rule '{key}': {problem}")

    pack = layout_pack_manifest(template["template"]["layout_pack"]["name"])
    if pack["version"] != template["template"]["layout_pack"]["version"]:
        report.add("template: versi layout pack tidak cocok")
    needed = list(pack["required_rules"])
    sources = {s.get("source") for s in template["structure"]}
    for source, keys in pack.get("conditional_rules", {}).items():
        if source in sources:
            needed += keys
    for key in needed:
        rule = template["rules"].get(key)
        if rule is None or rule["value"] is None:
            report.add(f"template: rule '{key}' wajib diisi untuk layout pack '{pack['name']}' (nilai belum diketahui)")

    keys = [s["key"] for s in template["structure"]]
    if len(keys) != len(set(keys)):
        report.add("template: key structure duplikat")
    return report


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------

def iter_nodes(node: Any) -> Iterator[dict]:
    """Iterasi seluruh node (block & inline) secara depth-first."""
    if isinstance(node, dict):
        if "type" in node:
            yield node
        for child in node.get("content", []) if isinstance(node.get("content"), list) else []:
            yield from iter_nodes(child)
    elif isinstance(node, list):
        for child in node:
            yield from iter_nodes(child)


def validate_document(
    document: dict,
    template: dict,
    references: list[dict],
    asset_dir: Path | None,
) -> ValidationReport:
    report = ValidationReport()
    _schema_errors("document.schema.json", document, "document", report)
    _schema_errors("reference.schema.json", references, "references", report)
    if not report.ok:
        return report

    # --- section vs structure ------------------------------------------------
    structure = {s["key"]: s for s in template["structure"]}
    order = [s["key"] for s in template["structure"]]
    counts: dict[str, int] = {}
    last_index = -1
    for sec in document["sections"]:
        key = sec["section_key"]
        item = structure.get(key)
        if item is None or item["kind"] != "editable":
            report.add(f"document: section '{sec['id']}' memakai section_key '{key}' yang tidak ada/tidak dapat diedit di template")
            continue
        idx = order.index(key)
        if idx < last_index:
            report.add(f"document: section '{sec['id']}' ('{key}') tidak sesuai urutan structure template")
        last_index = max(last_index, idx)
        counts[key] = counts.get(key, 0) + 1
        if item.get("title_locked"):
            if sec.get("title") and sec["title"] != item.get("title"):
                report.warn(f"document: judul section '{sec['id']}' diabaikan; judul ditetapkan template: {item.get('title')}")
        elif item["render_as"] in ("chapter", "appendix") and not (sec.get("title") or "").strip():
            report.add(f"document: section '{sec['id']}' wajib memiliki judul")
    for key, item in structure.items():
        if item["kind"] != "editable":
            continue
        n = counts.get(key, 0)
        if item.get("required") and n == 0:
            report.add(f"document: section wajib '{key}' belum ada")
        if n < item.get("min", 0):
            report.add(f"document: section '{key}' minimal {item['min']}")
        if item.get("max") is not None and n > item["max"]:
            report.add(f"document: section '{key}' maksimal {item['max']}")

    # --- metadata wajib per halaman -------------------------------------------
    present_keys = {s["section_key"] for s in document["sections"]}
    for item in template["structure"]:
        if item["kind"] == "editable" and item["key"] not in present_keys:
            continue
        for path in item.get("requires_metadata", []):
            if not _has_meta(document["metadata"], path):
                report.add(f"document: metadata '{path}' wajib diisi untuk halaman '{item['key']}'")

    _check_content_rules(document, template, report)

    # --- ID unik & indeks target --------------------------------------------
    seen: set[str] = set()
    targets: dict[str, str] = {}
    for sec in document["sections"]:
        if sec["id"] in seen:
            report.add(f"document: id duplikat '{sec['id']}'")
        seen.add(sec["id"])
        for node in iter_nodes(sec["content"]["content"]):
            nid = (node.get("attrs") or {}).get("id")
            if nid is None:
                continue
            if nid in seen:
                report.add(f"document: id duplikat '{nid}'")
            seen.add(nid)
            if node["type"] in ("figure", "table", "heading") or (
                node["type"] == "equation" and node["attrs"].get("numbered", True)
            ):
                targets[nid] = node["type"]

    ref_ids = {r["id"] for r in references}
    if len(ref_ids) != len(references):
        report.add("references: id referensi duplikat")

    # --- referensi silang, sitasi, aset, persamaan ----------------------------
    for sec in document["sections"]:
        for node in _iter_all_inline(sec["content"]["content"]):
            t = node["type"]
            if t == "cross_ref" and node["attrs"]["target_id"] not in targets:
                report.add(f"document: cross_ref ke '{node['attrs']['target_id']}' tidak ditemukan (atau tidak bernomor)")
            elif t == "citation":
                for rid in node["attrs"]["reference_ids"]:
                    if rid not in ref_ids:
                        report.add(f"document: sitasi ke referensi '{rid}' tidak ditemukan")
            elif t == "figure":
                aid = node["attrs"]["asset_id"]
                path = find_asset(asset_dir, aid) if asset_dir is not None else None
                if path is None:
                    report.add(f"document: aset gambar '{aid}' tidak ditemukan")
                else:
                    problem = check_image(path)
                    if problem:
                        report.add(f"document: aset gambar '{aid}': {problem}")
            elif t == "equation":
                try:
                    check_math(node["attrs"]["latex_math"])
                except MathError as exc:
                    report.add(f"document: persamaan '{node['attrs']['id']}': {exc}")
    return report


def _has_meta(meta: dict, path: str) -> bool:
    cur: Any = meta
    for part in path.split("."):
        if isinstance(cur, list) and part.isdigit():
            cur = cur[int(part)] if int(part) < len(cur) else None
        elif isinstance(cur, dict):
            cur = cur.get(part)
        else:
            cur = None
        if cur in (None, "", []):
            return False
    return True


def _plain_text(nodes: list) -> str:
    return " ".join(n["text"] for n in iter_nodes(nodes) if n["type"] == "text")


def _rule(template: dict, key: str):
    r = template["rules"].get(key)
    return None if r is None else r["value"]


def _check_content_rules(document: dict, template: dict, report: ValidationReport) -> None:
    """Aturan isi dari pedoman yang bisa diperiksa otomatis."""
    structure = {s["key"]: s for s in template["structure"]}
    max_level = _rule(template, "heading.max_level")
    eq_required = _rule(template, "equation.numbering_required")
    max_words = _rule(template, "abstract.max_words")
    kw_min, kw_max = _rule(template, "abstract.keywords_min"), _rule(template, "abstract.keywords_max")

    for sec in document["sections"]:
        item = structure.get(sec["section_key"])
        if item is None:
            continue
        nodes = sec["content"]["content"]
        for n in iter_nodes(nodes):
            a = n.get("attrs") or {}
            if n["type"] == "heading":
                if max_level and a["level"] > max_level:
                    report.add(f"document: judul '{a['id']}' tingkat {a['level']} melebihi batas template ({max_level})")
                if _plain_text(n.get("content", [])).rstrip().endswith("."):
                    report.warn(f"document: judul '{a['id']}' tidak boleh diakhiri titik")
            elif n["type"] == "equation" and eq_required and not a.get("numbered", True):
                report.add(f"document: persamaan '{a['id']}' wajib bernomor menurut template")
            elif n["type"] in ("figure", "table") and a.get("caption", "").rstrip().endswith("."):
                report.warn(f"document: keterangan '{a['id']}' tidak boleh diakhiri titik")
        if item.get("render_as") == "abstract":
            words = len(_plain_text(nodes).split())
            if max_words and words > max_words:
                report.warn(f"document: abstrak '{sec['id']}' {words} kata, melebihi batas {max_words}")
            field_name = (item.get("params") or {}).get("keywords_field")
            if field_name:
                n_kw = len(document["metadata"].get(field_name) or [])
                if (kw_min and n_kw < kw_min) or (kw_max and n_kw > kw_max):
                    report.warn(f"document: jumlah kata kunci '{field_name}' {n_kw}, seharusnya {kw_min}–{kw_max}")


def _iter_all_inline(blocks: list) -> Iterator[dict]:
    """Semua node termasuk isi footnote (iter_nodes sudah menelusuri `content` footnote)."""
    return iter_nodes(blocks)


ASSET_EXTENSIONS = (".png", ".jpg", ".jpeg")
MAX_ASSET_BYTES = 10 * 1024 * 1024
_MAGIC = {".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}


def check_image(path: Path) -> str | None:
    """Pemeriksaan dasar PoC: ukuran & magic bytes sesuai ekstensi.

    Renderer produksi (M5) juga harus re-encode gambar (Pillow) dan membuang metadata.
    """
    size = path.stat().st_size
    if size > MAX_ASSET_BYTES:
        return f"ukuran {size} byte melebihi batas {MAX_ASSET_BYTES}"
    with path.open("rb") as fh:
        head = fh.read(8)
    if not head.startswith(_MAGIC[path.suffix.lower()]):
        return "isi file bukan gambar PNG/JPEG yang valid"
    return None


def find_asset(asset_dir: Path, asset_id: str) -> Path | None:
    for ext in ASSET_EXTENSIONS:
        p = asset_dir / f"{asset_id}{ext}"
        if p.is_file():
            return p
    return None


def require_valid(document: dict, template: dict, references: list[dict], asset_dir: Path | None) -> None:
    t = validate_template(template)
    if not t.ok:
        raise ValidationFailed(t.errors)
    d = validate_document(document, template, references, asset_dir)
    if not d.ok:
        raise ValidationFailed(d.errors)
