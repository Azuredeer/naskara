"""Seed pedoman resmi + template draf dari template-library (idempoten): FMIPA USK 2024, FKP USK 2024, FH USK
2018-2023, dan Fakultas Teknik USK (template umum + template prodi).

Aturan pedoman dibentuk dari template draf di template-library sehingga provenance hanya ditulis di satu tempat
(poc/scripts/build_*_template.py). Status semua aturan: extracted (wajib diverifikasi approver sebelum terbit).

Pedoman yang sudah dibuat admin lewat aplikasi (mis. FKP-USK dengan PDF yang diunggah) dipakai apa adanya: hanya
kolom yang masih kosong yang diisi, lalu kutipan aturan diperiksa ke PDF pedoman tersebut.
"""

import json
from datetime import UTC, date, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import ExtractionMethod, GuidelineStatus, IssueStatus, RuleStatus, ScopeType
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule, GuidelineSource
from app.modules.org.models import Faculty, StudyProgram, University
from app.modules.templates.models import Template, TemplateVersion
from app.modules.templates.schemas import ImportIn
from app.modules.templates.service import import_snapshot

REPO_ROOT = Path(__file__).resolve().parents[3]
SEED_DIR = Path(__file__).resolve().parent.parent / "seed"
SEED_FILE = SEED_DIR / "fmipa-usk-2024" / "guideline.json"
FKP_SEED_FILE = SEED_DIR / "fkp-usk-2024" / "guideline.json"
FH_SEED_FILE = SEED_DIR / "fh-usk-2018" / "guideline.json"
FKG_SEED_FILE = SEED_DIR / "fkg-usk-2026" / "guideline.json"
FP_SEED_FILE = SEED_DIR / "fp-usk-2021" / "guideline.json"
# Fakultas Teknik: pedoman umum (template untuk prodi tanpa panduan sendiri) + satu pedoman per prodi yang berpanduan
# Pedoman prodi lebih dulu: pilihan format template umum FT merujuk aturan pedoman prodi.
FT_SEED_FILES = [SEED_DIR / d / "guideline.json"
                 for d in ("ft-usk-ti", "ft-usk-tk", "ft-usk-tm", "ft-usk-d3tl", "ft-usk")]

_META_FIELDS = ("issuer", "document_number", "issued_on", "effective_from", "page_count", "printed_page_offset", "notes")


def _date(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None


def _meta_value(meta: dict, field: str):
    return _date(meta.get(field)) if field in ("issued_on", "effective_from") else meta.get(field)


def _guideline(db: Session, fac: Faculty, meta: dict, log: list[str]) -> Guideline:
    g = db.scalar(select(Guideline).where(Guideline.code == meta["code"]))
    if g is None:
        g = Guideline(scope_type=ScopeType.faculty, scope_id=fac.id, code=meta["code"], title=meta["title"],
                      status=GuidelineStatus(meta.get("status", "draft")),
                      **{f: _meta_value(meta, f) for f in _META_FIELDS})
        db.add(g)
        db.flush()
        log.append(f"pedoman {g.code}")
        return g
    filled = [f for f in _META_FIELDS if getattr(g, f) in (None, "") and meta.get(f) not in (None, "")]
    for f in filled:
        setattr(g, f, _meta_value(meta, f))
    if filled:
        log.append(f"pedoman {g.code}: dilengkapi {', '.join(filled)}")
    return g


def _check_quotes(db: Session, g: Guideline, log: list[str]) -> None:
    """Tautkan aturan berkutipan ke PDF pedoman pertama (bila sudah diunggah) dan periksa kutipannya."""
    from app.core.storage import get_storage
    from app.modules.files.models import StoredFile
    from app.modules.guidelines.source_service import link_rules_to_source

    src = db.scalar(select(GuidelineSource).where(GuidelineSource.guideline_id == g.id,
                                                  GuidelineSource.kind == "guideline_pdf")
                    .order_by(GuidelineSource.position).limit(1))
    if src is None:
        return
    pending = db.scalar(select(GuidelineRule.id).where(GuidelineRule.guideline_id == g.id,
                                                       GuidelineRule.source_file_id.is_(None),
                                                       GuidelineRule.source_quote.is_not(None)).limit(1))
    if pending is None:
        return
    r = link_rules_to_source(db, get_storage(), src, db.get(StoredFile, src.file_id), g, actor_id=None,
                             physical_pages=True)
    log.append(f"kutipan diperiksa ke PDF: {r['counts']}")


def seed_guideline(db: Session, seed_file: Path) -> list[str]:
    data = json.loads(seed_file.read_text(encoding="utf-8"))
    log: list[str] = []
    uni = db.scalar(select(University).where(University.code == data["university_code"]))
    fac = uni and db.scalar(select(Faculty).where(Faculty.university_id == uni.id,
                                                  Faculty.code == data["faculty_code"]))
    if not fac:
        raise RuntimeError("Fakultas belum ada. Jalankan `python -m app.cli seed-org` terlebih dahulu.")

    g = _guideline(db, fac, data["guideline"], log)
    files = data["template_files"] if "template_files" in data else [data["template_file"]]
    snapshots = [json.loads((REPO_ROOT / f).read_text(encoding="utf-8")) for f in files]
    # Pedoman tanpa template sendiri (mis. pedoman prodi yang dipakai sebagai pilihan format template fakultas)
    # membawa aturannya di berkas seed.
    guideline_rules = data.get("rules") or snapshots[0]["rules"]
    method = ExtractionMethod(data.get("extraction_method", "ai_assisted"))

    existing = set(db.scalars(select(GuidelineRule.code).where(GuidelineRule.guideline_id == g.id)))
    new_rules = 0
    # Semua template satu pedoman merujuk aturan yang sama; aturan diambil dari template pertama.
    for key, rule in sorted(guideline_rules.items(), key=lambda kv: kv[1]["source"]["guideline_rule_id"]):
        src = rule["source"]
        if src["guideline_rule_id"] in existing:
            continue
        # Template boleh menyimpang dengan alasan tercatat; pedoman tetap memakai nilai resminya.
        official = rule["value"]
        if src.get("override_reason"):
            official = data.get("official_values", {}).get(key, rule["value"])
        db.add(GuidelineRule(guideline_id=g.id, code=src["guideline_rule_id"], rule_key=key,
                             candidate_value=official, source_page=src.get("page"), source_quote=src.get("quote"),
                             extraction_method=method,
                             status=RuleStatus.extracted if rule["value"] is not None else RuleStatus.unknown,
                             note=src.get("note")))
        new_rules += 1
    db.flush()
    if new_rules:
        log.append(f"{new_rules} aturan pedoman")
    _check_quotes(db, g, log)

    codes = set(db.scalars(select(GuidelineIssue.code).where(GuidelineIssue.guideline_id == g.id)))
    now = datetime.now(UTC)
    added = 0
    for issue in data["issues"] if isinstance(data["issues"], list) else []:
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

    for snapshot in snapshots:
        tmeta = snapshot["template"]
        t = db.scalar(select(Template).where(Template.code == tmeta["code"]))
        # Nama template tidak berversi: samakan dengan template-library (mis. setelah pola nama diganti).
        if t is not None and t.name != tmeta["name"]:
            t.name = tmeta["name"]
            log.append(f"nama template {t.code}: {t.name}")
        has_version = t is not None and db.scalar(select(TemplateVersion.id).where(
            TemplateVersion.template_id == t.id, TemplateVersion.version == tmeta["version"]))
        if not has_version:
            # Template prodi (template.study_program terisi) dipasang di scope prodi itu; selain itu di scope fakultas.
            scope_type, scope_id = ScopeType.faculty, fac.id
            if tmeta.get("study_program"):
                sp = db.scalar(select(StudyProgram).where(StudyProgram.faculty_id == fac.id,
                                                          StudyProgram.name == tmeta["study_program"]))
                if sp is None:
                    raise RuntimeError(f"Prodi '{tmeta['study_program']}' belum ada. Jalankan `python -m app.cli seed-org`.")
                scope_type, scope_id = ScopeType.study_program, sp.id
            import_snapshot(db, ImportIn(scope_type=scope_type, scope_id=scope_id, snapshot=snapshot), None)
            log.append(f"template {tmeta['code']}@{tmeta['version']} (draft)")
    return log


def seed_fmipa(db: Session, seed_file: Path = SEED_FILE) -> list[str]:
    return seed_guideline(db, seed_file)


def seed_fkp(db: Session, seed_file: Path = FKP_SEED_FILE) -> list[str]:
    return seed_guideline(db, seed_file)


def seed_fh(db: Session, seed_file: Path = FH_SEED_FILE) -> list[str]:
    return seed_guideline(db, seed_file)


def seed_fkg(db: Session, seed_file: Path = FKG_SEED_FILE) -> list[str]:
    return seed_guideline(db, seed_file)


def seed_fp(db: Session, seed_file: Path = FP_SEED_FILE) -> list[str]:
    return seed_guideline(db, seed_file)


def seed_ft(db: Session, seed_files: list[Path] = FT_SEED_FILES) -> list[str]:
    return [line for f in seed_files for line in seed_guideline(db, f)]
