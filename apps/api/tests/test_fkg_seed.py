"""Pedoman & template FKG USK 2026 (seed dari template-library)."""

import json

from sqlalchemy import func, select

from app.cli import SEED_FILE as ORG_SEED
from app.cli import seed_org
from app.core.enums import RuleStatus, ScopeType
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.templates.models import Template
from app.seed_fmipa import FKG_SEED_FILE, REPO_ROOT, seed_fkg


def test_seed_fkg_creates_rules_issues_and_faculty_templates(db):
    seed_org(db, json.loads(ORG_SEED.read_text(encoding="utf-8")))
    log = seed_fkg(db)
    g = db.scalar(select(Guideline).where(Guideline.code == "FKG-USK"))
    assert g is not None and g.printed_page_offset == 8 and g.page_count == 89
    by_key = {r.rule_key: r for r in db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == g.id))}
    # Nilai inti pedoman FKG (hlm. 25-27 = PDF 33-35)
    assert by_key["page.margin_left"].candidate_value == {"amount": 4, "unit": "cm"}
    assert by_key["page.margin_bottom"].candidate_value == {"amount": 3, "unit": "cm"}
    assert by_key["heading.chapter.number_style"].candidate_value == "arabic"
    assert by_key["heading.chapter.font_size"].candidate_value == {"amount": 12, "unit": "pt"}
    assert by_key["pagination.main_matter_position"].candidate_value == "top_right"
    assert by_key["pagination.chapter_page_position"].candidate_value == "bottom_center"
    assert by_key["citation.style"].candidate_value == "numeric"
    assert by_key["abstract.max_words"].candidate_value == 250
    assert all(r.status == RuleStatus.extracted and r.source_quote for r in by_key.values())
    assert db.scalar(select(func.count()).select_from(GuidelineIssue).where(GuidelineIssue.guideline_id == g.id)) == 7
    templates = {t.code: t for t in db.scalars(select(Template).where(Template.code.like("FKG-%")))}
    assert set(templates) == {"FKG-USK-2026-SKRIPSI", "FKG-USK-2026-PROPOSAL", "FKG-USK-2026-TESIS"}
    assert all(t.scope_type == ScopeType.faculty and t.scope_id == g.scope_id for t in templates.values())
    assert templates["FKG-USK-2026-SKRIPSI"].name == "Template Tugas Akhir - Fakultas Kedokteran Gigi - Universitas Syiah Kuala"
    assert any("template FKG-USK-2026-SKRIPSI" in x for x in log)
    assert seed_fkg(db) == []  # idempoten


def test_fkg_template_library_matches_seed():
    seed = json.loads(FKG_SEED_FILE.read_text(encoding="utf-8"))
    snaps = [json.loads((REPO_ROOT / f).read_text(encoding="utf-8")) for f in seed["template_files"]]
    assert len(snaps) == 3 and all(s["rules"] == snaps[0]["rules"] for s in snaps)
    assert {s["template"]["document_type"] for s in snaps} == {"undergraduate_thesis", "undergraduate_thesis_proposal",
                                                                "masters_thesis"}
    assert all(f.startswith("template-library/fakultas-kedokteran-gigi/") for f in seed["template_files"])
    assert all(s["template"]["layout_pack"]["version"] == "0.3.0" for s in snaps)
    skripsi = next(s for s in snaps if s["template"]["document_type"] == "undergraduate_thesis")
    chapters = [s["title"] for s in skripsi["structure"] if s.get("render_as") == "chapter"]
    assert chapters == ["PENDAHULUAN", "TINJAUAN PUSTAKA", "KERANGKA KONSEP DAN HIPOTESIS", "METODE PENELITIAN",
                        "HASIL PENELITIAN", "PEMBAHASAN", "KESIMPULAN DAN SARAN"]
    issue_codes = {i["code"] for i in seed["issues"]}
    notes = [r["source"]["note"] or "" for r in skripsi["rules"].values()]
    assert all(code in issue_codes for n in notes for code in __import__("re").findall(r"FKG-I\d+", n))
