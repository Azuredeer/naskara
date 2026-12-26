"""Pedoman & template FH USK 2018-2023 (seed dari template-library)."""

import json

from sqlalchemy import func, select

from app.cli import SEED_FILE as ORG_SEED
from app.cli import seed_org
from app.core.enums import RuleStatus, ScopeType
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.org.models import StudyProgram
from app.modules.templates.models import Template
from app.seed_fmipa import FH_SEED_FILE, REPO_ROOT, seed_fh


def test_seed_fh_creates_prodi_and_general_templates(db):
    seed_org(db, json.loads(ORG_SEED.read_text(encoding="utf-8")))
    log = seed_fh(db)
    g = db.scalar(select(Guideline).where(Guideline.code == "FH-USK"))
    assert g is not None and g.printed_page_offset == 6 and g.page_count == 93
    by_key = {r.rule_key: r for r in db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == g.id))}
    # Nilai inti pedoman FH (hlm. 43-45 = PDF 49-51)
    assert by_key["page.margin_top"].candidate_value == {"amount": 4, "unit": "cm"}
    assert by_key["page.margin_right"].candidate_value == {"amount": 3, "unit": "cm"}
    assert by_key["typography.line_spacing"].candidate_value == 2
    assert by_key["pagination.main_matter_position"].candidate_value == "top_right"
    assert all(r.status == RuleStatus.extracted and r.source_quote for r in by_key.values())
    assert db.scalar(select(func.count()).select_from(GuidelineIssue).where(GuidelineIssue.guideline_id == g.id)) == 9
    templates = {t.code: t for t in db.scalars(select(Template).where(Template.code.like("FH-%")))}
    prodi = {"FH-USK-2018-SKRIPSI-HK", "FH-USK-2018-MEMORANDUM-HK", "FH-USK-2018-STUDIKASUS-HK", "FH-USK-2018-UP-HK"}
    general = {"FH-USK-2018-TA", "FH-USK-2018-PROPOSAL", "FH-USK-2018-TESIS"}
    assert set(templates) == prodi | general
    for code in prodi:
        t = templates[code]
        assert t.scope_type == ScopeType.study_program and db.get(StudyProgram, t.scope_id).name == "Ilmu Hukum"
        assert " - Ilmu Hukum - Fakultas Hukum - " in t.name
    # Template umum FH (prodi tanpa panduan sendiri) di cakupan fakultas
    assert all(templates[c].scope_type == ScopeType.faculty and templates[c].scope_id == g.scope_id for c in general)
    assert templates["FH-USK-2018-TA"].name == "Template Tugas Akhir - Fakultas Hukum - Universitas Syiah Kuala"
    assert any("template FH-USK-2018-SKRIPSI-HK" in x for x in log)
    assert seed_fh(db) == []  # idempoten


def test_fh_template_library_matches_seed():
    seed = json.loads(FH_SEED_FILE.read_text(encoding="utf-8"))
    snaps = [json.loads((REPO_ROOT / f).read_text(encoding="utf-8")) for f in seed["template_files"]]
    assert len(snaps) == 7 and all(s["rules"] == snaps[0]["rules"] for s in snaps)  # semua merujuk aturan yang sama
    assert all(f.startswith("template-library/fakultas-hukum/") for f in seed["template_files"])
    assert {s["template"]["variant"] for s in snaps} == {"skripsi", "memorandum_hukum", "studi_kasus", "yuridis_normatif"}
    issue_codes = {i["code"] for i in seed["issues"]}
    for key, rule in snaps[0]["rules"].items():
        note = rule["source"]["note"] or ""
        if "ISU " in note:
            assert note.split("ISU ")[1].split(":")[0] in issue_codes, key
