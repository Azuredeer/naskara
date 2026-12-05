"""Hasil ekstraksi → aturan pedoman (dengan sumber), isu, dan snapshot template draf.

Aturan main:
- Nilai divalidasi terhadap rule registry; nilai tidak sah dikosongkan (status unknown) dan dijelaskan.
- Kutipan diverifikasi ke teks berkas (verify.py). Kutipan yang tidak ditemukan menurunkan keyakinan dan ditandai.
- Fakta style Word dipakai bila panduan tertulis tidak menyebut aturan itu; bila bertentangan, teks panduan menang
  dan dibuat isu.
- Aturan wajib (registry & layout pack) yang tidak ditemukan dibuat kosong (unknown): template tidak dapat
  diterbitkan sebelum peninjau mengisinya dari peraturan resmi. Tidak ada nilai yang dikarang.
"""

import json
import re
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from uskcore.validate import check_rule_value, layout_pack_manifest, registry, schema_errors

from app.core.enums import ExtractionMethod, IssueStatus, QuoteCheck, RuleStatus, SourceKind
from app.modules.extraction.claude import ExtractedSection, ExtractionResult
from app.modules.extraction.guide import METADATA_FIELDS
from app.modules.extraction.sources import SourceDoc
from app.modules.extraction.verify import check_quote

CONFIDENCE = {"high": Decimal("0.90"), "medium": Decimal("0.70"), "low": Decimal("0.50")}
LAYOUT_PACK = "basic"
KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
DOC_TYPE_LABEL = {"undergraduate_thesis": "Laporan Tugas Akhir/Skripsi", "undergraduate_thesis_proposal":
                  "Proposal Tugas Akhir", "masters_thesis": "Tesis"}


@dataclass
class RuleDraft:
    rule_key: str
    value: Any
    status: RuleStatus
    method: ExtractionMethod
    confidence: Decimal | None
    page: int | None
    quote: str | None
    quote_check: str | None
    source_index: int | None
    note: str | None


@dataclass
class IssueDraft:
    code: str
    description: str
    pages: list[int] | None
    location: str | None
    proposed_resolution: str | None
    status: IssueStatus = IssueStatus.open


@dataclass
class Built:
    rules: list[RuleDraft] = field(default_factory=list)
    issues: list[IssueDraft] = field(default_factory=list)
    structure: list[dict[str, Any]] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)


def _doc(sources: list[SourceDoc], index: int | None) -> SourceDoc | None:
    return sources[index] if index is not None and 0 <= index < len(sources) else None


def _join(*parts: str | None) -> str | None:
    s = " ".join(p.strip() for p in parts if p and p.strip())
    return s or None


def build(result: ExtractionResult, sources: list[SourceDoc]) -> Built:
    out = Built()
    reg = registry()["rules"]
    issue_no = 0

    def issue(text: str, *, page: int | None = None, src: int | None = None, resolution: str | None = None) -> None:
        nonlocal issue_no
        issue_no += 1
        d = _doc(sources, src)
        out.issues.append(IssueDraft(code=f"AI{issue_no:02d}", description=text[:2000], pages=[page] if page else None,
                                     location=d.filename if d else None, proposed_resolution=resolution))

    # 1) Aturan dari Claude
    by_key: dict[str, RuleDraft] = {}
    for r in result.rules:
        d = _doc(sources, r.source_file_index)
        if r.key not in reg:
            issue(f"Aturan belum didukung aplikasi (kunci '{r.key}'): {r.quote}", page=r.page, src=r.source_file_index)
            continue
        problem = None
        try:
            value = json.loads(r.value_json)
        except ValueError:
            value, problem = None, f"nilai bukan JSON: {r.value_json[:80]}"
        if problem is None:
            problem = check_rule_value(r.key, value)
            if problem:
                value = None
        check = check_quote(d, r.page, r.quote) if d else None
        confidence = CONFIDENCE[r.confidence]
        if check and check.status == "not_found":
            confidence = min(confidence, Decimal("0.30"))
        draft = RuleDraft(
            rule_key=r.key, value=value, status=RuleStatus.extracted if value is not None else RuleStatus.unknown,
            method=ExtractionMethod.ai_assisted, confidence=confidence,
            page=check.page if check else r.page, quote=r.quote[:1000], quote_check=check.status if check else None,
            source_index=r.source_file_index,
            note=_join(r.note, f"Nilai tidak sah ({problem}); isi manual." if problem else None,
                       "Kutipan tidak ditemukan di berkas — periksa sebelum menyetujui."
                       if check and check.status == "not_found" else None,
                       "Halaman hasil scan — cocokkan dengan gambar halaman."
                       if check and check.status == "unverifiable" else None),
        )
        prev = by_key.get(r.key)
        if prev is not None:
            if prev.value != draft.value and draft.value is not None and prev.value is not None:
                issue(f"Nilai '{r.key}' berbeda di dua tempat: {json.dumps(prev.value, ensure_ascii=False)} "
                      f"(hlm. {prev.page}) vs {json.dumps(draft.value, ensure_ascii=False)} (hlm. {draft.page}).",
                      page=draft.page, src=draft.source_index, resolution="Pilih nilai sesuai peraturan yang berlaku.")
            if (draft.confidence or 0) <= (prev.confidence or 0):
                continue
        by_key[r.key] = draft

    # 2) Fakta style Word (tanpa AI)
    for d in sources:
        for f in d.style_facts:
            existing = by_key.get(f.rule_key)
            if existing is not None and existing.value is not None:
                written = _doc(sources, existing.source_index)
                if existing.value != f.value and written is not None and written.kind == SourceKind.guideline_pdf:
                    word_value = json.dumps(f.value, ensure_ascii=False)
                    issue(f"Template Word ({d.filename}) memakai {f.rule_key} = {word_value}, "
                          f"sedangkan panduan tertulis {json.dumps(existing.value, ensure_ascii=False)}.",
                          page=existing.page, src=existing.source_index,
                          resolution="Dipakai nilai panduan tertulis; ubah bila template Word yang berlaku.")
                continue
            if check_rule_value(f.rule_key, f.value):
                continue
            by_key[f.rule_key] = RuleDraft(
                rule_key=f.rule_key, value=f.value, status=RuleStatus.extracted, method=ExtractionMethod.document_style,
                confidence=Decimal("0.95"), page=1, quote=f.evidence, quote_check=QuoteCheck.document_style.value,
                source_index=d.index, note="Dibaca langsung dari pengaturan dokumen Word.")

    # 3) Aturan wajib yang tidak ditemukan
    manifest = layout_pack_manifest(LAYOUT_PACK) or {}
    required = {k for k, s in reg.items() if s.get("required")} | set(manifest.get("required_rules", []))
    missing = sorted(k for k in required if k not in by_key)
    for k in missing:
        by_key[k] = RuleDraft(rule_key=k, value=None, status=RuleStatus.unknown, method=ExtractionMethod.ai_assisted,
                              confidence=None, page=None, quote=None, quote_check=None, source_index=None,
                              note="Tidak ditemukan di dokumen yang diunggah. Isi dari peraturan resmi (sertakan "
                                   "halaman & kutipan) atau tambahkan dokumen pendukung.")
    out.rules = [by_key[k] for k in sorted(by_key)]

    # 4) Isu & aturan yang belum didukung dari Claude
    for i in result.issues:
        issue(_join(i.title + ":", i.description, f'Kutipan: "{i.quote}"' if i.quote else None) or i.title,
              page=i.page, src=i.source_file_index, resolution=i.proposed_resolution)
    for u in result.unsupported:
        issue(_join("Belum didukung aplikasi:", u.description, f'Kutipan: "{u.quote}"' if u.quote else None) or "",
              page=u.page, src=u.source_file_index, resolution="Perlu penambahan kunci aturan oleh tim pengembang.")

    # 5) Struktur
    out.structure = _structure(result.structure, sources, issue)
    if not out.structure:
        issue("Struktur dokumen (urutan halaman & bab) tidak ditemukan; template tidak dapat dibuat otomatis.",
              resolution="Unggah panduan yang memuat sistematika/kerangka penulisan.")

    checks = [r.quote_check for r in out.rules if r.quote_check]
    out.summary = {
        "rules_found": sum(1 for r in out.rules if r.value is not None),
        "rules_missing": len(missing),
        "rules_from_word_style": sum(1 for r in out.rules if r.method == ExtractionMethod.document_style),
        "quotes": {s: checks.count(s) for s in sorted(set(checks))},
        "issues": len(out.issues),
        "sections": len(out.structure),
    }
    return out


def _structure(items: list[ExtractedSection], sources: list[SourceDoc], issue: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    allowed_meta = set(METADATA_FIELDS)
    for s in items:
        key = re.sub(r"[^a-z0-9_]", "_", s.key.lower()).strip("_")[:40]
        if not KEY_RE.match(key or "") or key in seen:
            issue(f"Bagian struktur '{s.key}' diabaikan (kunci tidak sah atau ganda).", page=s.page,
                  src=s.source_file_index)
            continue
        if (s.kind == "generated" and not s.source) or (s.kind == "editable" and not s.render_as):
            issue(f"Bagian struktur '{s.title or key}' diabaikan: jenisnya tidak lengkap.", page=s.page,
                  src=s.source_file_index)
            continue
        item: dict[str, Any] = {"key": key, "kind": s.kind}
        if s.kind == "generated":
            item["source"] = s.source
        else:
            item["render_as"] = s.render_as
        for f in ("title", "toc_title"):
            v = getattr(s, f)
            if v is not None:
                item[f] = v[:120]
        for f in ("title_locked", "hide_page_number", "required", "repeatable"):
            if getattr(s, f):
                item[f] = True
        if s.min is not None and s.min >= 0:
            item["min"] = s.min
        if s.max is not None and s.max >= 1:
            item["max"] = s.max
        if s.repeatable and s.max is None:
            item["max"] = None
        if s.min_items is not None and s.min_items >= 0:
            item["min_items"] = s.min_items
        if s.default_headings:
            item["default_headings"] = [h[:200] for h in s.default_headings][:30]
        meta = [m for m in s.requires_metadata if m in allowed_meta]
        if meta:
            item["requires_metadata"] = meta
        params: dict[str, Any] = {}
        for p in s.params:
            name = re.sub(r"[^a-z0-9_]", "_", p.name.lower())[:40]
            if p.lines:
                params[name] = [x[:500] for x in p.lines][:30]
            elif p.text:
                params[name] = p.text[:2000]
        if params:
            item["params"] = params
        d = _doc(sources, s.source_file_index)
        if s.quote or s.page:
            page = check_quote(d, s.page, s.quote).page if (d and s.quote) else s.page
            item["source_ref"] = {"page": page if page and page >= 1 else None, "quote": (s.quote or None)}
        seen.add(key)
        out.append(item)
    if not any(i["kind"] == "editable" for i in out):
        return []
    return out


def snapshot(*, built: Built, rule_codes: dict[str, str], code: str, name: str, document_type: str,
             variant: str | None, version: str, names: dict[str, str | None], guideline: dict[str, Any]
             ) -> dict[str, Any]:
    manifest = layout_pack_manifest(LAYOUT_PACK) or {"version": "0.0.0"}
    rules = {}
    for r in built.rules:
        rules[r.rule_key] = {"value": r.value, "status": r.status.value,
                             "source": {"guideline_rule_id": rule_codes[r.rule_key],
                                        "page": r.page if r.page and r.page >= 1 else None,
                                        "quote": r.quote, "inherited_from": None, "note": r.note}}
    return {
        "schema_version": "1.0.0",
        "template": {"code": code, "name": name[:200], "university": names.get("university"),
                     "faculty": names.get("faculty"), "study_program": names.get("study_program"),
                     "document_type": document_type, "variant": variant, "version": version, "status": "draft",
                     "is_dummy": False, "layout_pack": {"name": LAYOUT_PACK, "version": manifest["version"]},
                     "guideline": guideline},
        "rules": rules,
        "structure": built.structure,
    }


def snapshot_errors(snap: dict[str, Any]) -> list[str]:
    return schema_errors(snap)


def template_code(guideline_code: str, document_type: str) -> str:
    base = re.sub(r"[^A-Z0-9-]+", "-", f"{guideline_code}-{document_type}".upper()).strip("-")
    return base[:64] if len(base) >= 3 else f"TPL-{uuid.uuid4().hex[:8].upper()}"
