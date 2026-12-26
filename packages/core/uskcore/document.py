"""Validasi dokumen (document.schema.json) terhadap snapshot template yang dikunci.

Dua lapis:
- validate_draft: syarat SIMPAN (autosave). Melindungi integritas & keamanan: bentuk JSON, ID unik,
  section ada di template dan dapat diedit, aset & referensi milik pemilik, persamaan lolos allowlist.
  Dokumen setengah jadi tetap boleh disimpan.
- validate_complete: syarat RENDER. Ditambah kelengkapan: section wajib/urutan/jumlah, metadata halaman,
  target referensi silang, aturan isi dari pedoman (sebagian berupa peringatan).
"""

import hashlib
import json
from collections.abc import Iterator
from functools import cache
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from uskcore.mathguard import MathError, check_math
from uskcore.options import for_document, unknown_choices
from uskcore.paths import schema_dir
from uskcore.validate import ValidationReport


@cache
def _schema() -> dict[str, Any]:
    return json.loads((schema_dir() / "document.schema.json").read_text(encoding="utf-8"))


@cache
def _validator() -> Draft202012Validator:
    return Draft202012Validator(_schema(), format_checker=FormatChecker())


@cache
def _section_validator() -> Draft202012Validator:
    """Validator satu section ($defs/section), sama persis dengan yang dipakai skema dokumen untuk tiap item."""
    schema = _schema()
    sub = {k: schema[k] for k in ("$schema", "$id", "$defs") if k in schema} | {"$ref": "#/$defs/section"}
    return Draft202012Validator(sub, format_checker=FormatChecker())


# Section yang sudah terbukti valid (sidik jari isi -> True). Saat autosave biasanya hanya satu bab yang berubah,
# jadi bab lain tidak perlu divalidasi ulang. Validasi skema murni fungsi dari isi section, jadi aman di-cache.
_VALID_SECTIONS: dict[str, bool] = {}
_VALID_SECTIONS_MAX = 20_000


def _section_key(section: Any) -> str:
    raw = json.dumps(section, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.blake2b(raw.encode("utf-8"), digest_size=20).hexdigest()


def document_schema_version() -> str:
    return _schema()["properties"]["schema_version"]["const"]


def _format(err: Any, prefix: list[Any]) -> tuple[list[Any], str]:
    path = prefix + list(err.absolute_path)
    loc = "/".join(str(p) for p in path) or "(root)"
    # Pesan oneOf dari jsonschema sangat panjang (seluruh node); cukup lokasi + ringkasan.
    msg = "bentuk node tidak dikenali atau atributnya tidak valid" if err.validator == "oneOf" else err.message
    return path, f"{loc}: {msg[:300]}"


def schema_errors(document: Any) -> list[str]:
    sections = document.get("sections") if isinstance(document, dict) else None
    if not isinstance(sections, list):
        found = [_format(e, []) for e in _validator().iter_errors(document)]
    else:
        # Bagian atas dokumen tanpa isi bab, lalu tiap bab sendiri-sendiri (hasil identik dengan validasi utuh).
        found = [_format(e, []) for e in _validator().iter_errors({**document, "sections": []})]
        for i, sec in enumerate(sections):
            key = _section_key(sec)
            if key in _VALID_SECTIONS:
                continue
            errs = [_format(e, ["sections", i]) for e in _section_validator().iter_errors(sec)]
            if errs:
                found.extend(errs)
            else:
                if len(_VALID_SECTIONS) >= _VALID_SECTIONS_MAX:
                    _VALID_SECTIONS.clear()
                _VALID_SECTIONS[key] = True
    return [msg for _, msg in sorted(found, key=lambda x: [(0, p, "") if isinstance(p, int) else (1, 0, str(p))
                                                             for p in x[0]])]


def iter_nodes(node: Any) -> Iterator[dict]:
    """Semua node (block & inline, termasuk isi footnote) secara depth-first."""
    if isinstance(node, dict):
        if "type" in node:
            yield node
        content = node.get("content")
        if isinstance(content, list):
            for child in content:
                yield from iter_nodes(child)
    elif isinstance(node, list):
        for child in node:
            yield from iter_nodes(child)


def plain_text(nodes: list) -> str:
    return " ".join(n["text"] for n in iter_nodes(nodes) if n.get("type") == "text")


def _rule(template: dict, key: str) -> Any:
    r = template["rules"].get(key)
    return None if r is None else r["value"]


def has_meta(meta: dict, path: str) -> bool:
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


def validate_draft(document: dict, template: dict, *, asset_ids: set[str],
                   reference_ids: set[str]) -> ValidationReport:
    report = ValidationReport()
    for e in schema_errors(document):
        report.add(f"document: {e}")
    if not report.ok:
        return report
    for choice in unknown_choices(template, document):
        report.warn(f"pilihan format '{choice}' tidak dikenal template; pilihan bawaan dipakai")
    template, document, dropped = for_document(template, document)
    for sec in dropped:
        report.warn(f"bagian '{sec.get('title') or sec['section_key']}' tidak dipakai pada pilihan format ini dan "
                    "tidak dicetak", section_id=sec["id"])

    structure = {s["key"]: s for s in template["structure"]}
    seen: set[str] = set()
    for sec in document["sections"]:
        item = structure.get(sec["section_key"])
        if item is None or item["kind"] != "editable":
            report.add(f"section '{sec['id']}': section_key '{sec['section_key']}' tidak ada atau tidak dapat "
                       "diedit di template", section_id=sec["id"])
        if sec["id"] in seen:
            report.add(f"id duplikat '{sec['id']}'", section_id=sec["id"])
        seen.add(sec["id"])
        for node in iter_nodes(sec["content"]["content"]):
            attrs = node.get("attrs") or {}
            nid = attrs.get("id")
            if nid is not None:
                if nid in seen:
                    report.add(f"id duplikat '{nid}'", section_id=sec["id"], node_id=nid)
                seen.add(nid)
            t = node["type"]
            if t == "figure" and attrs["asset_id"] not in asset_ids:
                report.add(f"gambar '{nid}': aset '{attrs['asset_id']}' tidak ditemukan di dokumen ini",
                           section_id=sec["id"], node_id=nid)
            elif t == "citation":
                for rid in attrs["reference_ids"]:
                    if rid not in reference_ids:
                        report.add(f"sitasi ke referensi '{rid}' tidak ditemukan di pustaka Anda",
                                   section_id=sec["id"], node_id=nid)
            elif t == "equation":
                try:
                    check_math(attrs["latex_math"])
                except MathError as exc:
                    report.add(f"persamaan '{nid}': {exc}", section_id=sec["id"], node_id=nid)
    return report


def validate_complete(document: dict, template: dict, *, asset_ids: set[str],
                      reference_ids: set[str]) -> ValidationReport:
    report = validate_draft(document, template, asset_ids=asset_ids, reference_ids=reference_ids)
    if any(e.startswith("document:") for e in report.errors):
        return report
    template, document, _ = for_document(template, document)

    structure = {s["key"]: s for s in template["structure"]}
    order = [s["key"] for s in template["structure"]]
    counts: dict[str, int] = {}
    last_index = -1
    for sec in document["sections"]:
        item = structure.get(sec["section_key"])
        if item is None or item["kind"] != "editable":
            continue
        idx = order.index(sec["section_key"])
        if idx < last_index:
            report.add(f"section '{sec['id']}' ('{sec['section_key']}') tidak sesuai urutan template",
                       section_id=sec["id"])
        last_index = max(last_index, idx)
        counts[sec["section_key"]] = counts.get(sec["section_key"], 0) + 1
        # Judul bab boleh diganti mahasiswa; bila kosong, judul template dipakai.
        is_chapter = item.get("render_as") == "chapter"
        if item.get("title_locked") and not is_chapter:
            if sec.get("title") and sec["title"] != item.get("title"):
                report.warn(f"judul section '{sec['id']}' diabaikan; judul ditetapkan template: {item.get('title')}",
                            section_id=sec["id"])
        elif item.get("render_as") in ("chapter", "appendix") and not (
                (sec.get("title") or "").strip() or (is_chapter and (item.get("title") or "").strip())):
            report.add(f"section '{sec['id']}' wajib memiliki judul", section_id=sec["id"])
        if _is_empty(sec["content"]["content"]):
            report.warn(f"section '{sec.get('title') or item.get('title') or sec['section_key']}' masih kosong",
                        section_id=sec["id"])
    for key, item in structure.items():
        if item["kind"] != "editable":
            continue
        n = counts.get(key, 0)
        label = item.get("title") or key
        if item.get("required") and n == 0:
            report.add(f"section wajib '{label}' belum ada")
        if n < item.get("min", 0):
            report.add(f"section '{label}' minimal {item['min']}")
        if item.get("max") is not None and n > item["max"]:
            report.add(f"section '{label}' maksimal {item['max']}")

    present = {s["section_key"] for s in document["sections"]}
    for item in template["structure"]:
        if item["kind"] == "editable" and item["key"] not in present:
            continue
        for path in item.get("requires_metadata", []):
            if not has_meta(document["metadata"], path):
                page = item.get("title") or item.get("toc_title") or item["key"]
                report.add(f"metadata '{path}' wajib diisi untuk halaman '{page}'")

    targets: set[str] = set()
    for sec in document["sections"]:
        for node in iter_nodes(sec["content"]["content"]):
            a = node.get("attrs") or {}
            if node["type"] in ("figure", "heading") or (
                    node["type"] in ("equation", "table") and a.get("numbered", True)):
                targets.add(a["id"])
    for sec in document["sections"]:
        for node in iter_nodes(sec["content"]["content"]):
            if node["type"] == "cross_ref" and node["attrs"]["target_id"] not in targets:
                report.add(f"referensi silang ke '{node['attrs']['target_id']}' tidak ditemukan (atau tidak bernomor)",
                           section_id=sec["id"], node_id=(node.get("attrs") or {}).get("id"))
            if node["type"] == "heading" and not plain_text(node.get("content", [])).strip():
                report.add(f"judul '{node['attrs']['id']}' kosong", section_id=sec["id"], node_id=node["attrs"]["id"])

    _content_rules(document, template, report)
    return report


def _is_empty(blocks: list) -> bool:
    """Tidak ada teks dan tidak ada objek (tabel, gambar, persamaan)."""
    has_object = any(n.get("type") in ("table", "figure", "equation") for n in iter_nodes(blocks))
    return not has_object and not plain_text(blocks).strip()


def _content_rules(document: dict, template: dict, report: ValidationReport) -> None:
    """Aturan isi dari pedoman yang dapat diperiksa otomatis."""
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
                    report.add(f"judul '{a['id']}' tingkat {a['level']} melebihi batas template ({max_level})",
                               section_id=sec["id"], node_id=a["id"])
                if plain_text(n.get("content", [])).rstrip().endswith("."):
                    report.warn(f"judul '{a['id']}' tidak boleh diakhiri titik", section_id=sec["id"], node_id=a["id"])
            elif n["type"] == "equation" and eq_required and not a.get("numbered", True):
                report.add(f"persamaan '{a['id']}' wajib bernomor menurut template",
                           section_id=sec["id"], node_id=a["id"])
            elif n["type"] in ("figure", "table") and str(a.get("caption") or "").rstrip().endswith("."):
                report.warn(f"keterangan '{a['id']}' tidak boleh diakhiri titik", section_id=sec["id"], node_id=a["id"])
        if item.get("render_as") == "abstract":
            words = len(plain_text(nodes).split())
            if max_words and words > max_words:
                report.warn(f"abstrak '{sec['id']}' {words} kata, melebihi batas {max_words}", section_id=sec["id"])
            field_name = (item.get("params") or {}).get("keywords_field")
            if field_name:
                n_kw = len(document["metadata"].get(field_name) or [])
                if (kw_min and n_kw < kw_min) or (kw_max and n_kw > kw_max):
                    report.warn(f"jumlah kata kunci '{field_name}' {n_kw}, seharusnya {kw_min}–{kw_max}")


def _has_writing(blocks: list) -> bool:
    """Ada tulisan selain subjudul (subjudul bawaan template tidak dihitung), atau ada tabel/gambar/persamaan."""
    if any(n.get("type") in ("table", "figure", "equation") for n in iter_nodes(blocks)):
        return True
    return any(n.get("type") == "paragraph" and plain_text(n.get("content", [])).strip()
               for n in iter_nodes(blocks))


def document_progress(document: dict, template: dict) -> dict:
    """Progres kelengkapan untuk ditampilkan ke mahasiswa.

    - Bagian: setiap bagian yang dapat diedit di dokumen + bagian wajib yang belum ditambahkan; selesai bila berisi tulisan.
    - Data: isian metadata yang dibutuhkan halaman otomatis dan bagian yang ada; selesai bila terisi.
    """
    template, document, _ = for_document(template, document)
    structure = {s["key"]: s for s in template["structure"]}
    sections = [s for s in document["sections"] if structure.get(s["section_key"], {}).get("kind") == "editable"]
    present = {s["section_key"] for s in sections}
    missing_required = [k for k, s in structure.items()
                        if s["kind"] == "editable" and (s.get("required") or s.get("min", 0) > 0) and k not in present]
    written = sum(1 for s in sections if _has_writing(s["content"]["content"]))
    total = len(sections) + len(missing_required)
    paths = sorted({p for s in template["structure"] if s["kind"] == "generated" or s["key"] in present
                    for p in s.get("requires_metadata", [])})
    filled = sum(1 for p in paths if has_meta(document["metadata"], p))
    denom = total + len(paths)
    return {"sections_written": written, "sections_total": total, "data_filled": filled, "data_total": len(paths),
            "percent": round(100 * (written + filled) / denom) if denom else 0}
