"""Pedoman & template FKP USK 2024 (seed dari template-library) dan progres penyusunan per pedoman."""

import json

from sqlalchemy import func, select

from app.cli import SEED_FILE as ORG_SEED
from app.cli import seed_org
from app.core.enums import RuleStatus, ScopeType
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.templates.models import Template, TemplateVersion
from app.seed_fmipa import FKP_SEED_FILE, REPO_ROOT, seed_fkp
from tests.conftest import csrf_headers


def test_seed_fkp_creates_rules_issues_and_faculty_templates(db):
    seed_org(db, json.loads(ORG_SEED.read_text(encoding="utf-8")))
    log = seed_fkp(db)
    g = db.scalar(select(Guideline).where(Guideline.code == "FKP-USK"))
    assert g is not None and g.document_number == "4126/UN11/KPT/2024" and g.printed_page_offset == 6
    rules = list(db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == g.id)))
    by_key = {r.rule_key: r for r in rules}
    # Nilai inti pedoman FKP (hlm. 11 = PDF 17)
    assert by_key["page.margin_left"].candidate_value == {"amount": 4, "unit": "cm"}
    assert by_key["page.margin_bottom"].candidate_value == {"amount": 2.5, "unit": "cm"}
    assert by_key["typography.line_spacing"].candidate_value == 1.5
    assert by_key["paragraph.first_line_indent"].candidate_value == {"amount": 0, "unit": "cm"}
    assert by_key["abstract.max_words"].candidate_value == 300
    assert all(r.status == RuleStatus.extracted and r.source_quote for r in rules)
    assert db.scalar(select(func.count()).select_from(GuidelineIssue).where(GuidelineIssue.guideline_id == g.id)) == 7
    # Keempat prodi memakai pedoman yang sama: satu template fakultas per jenis dokumen
    templates = {t.code: t for t in db.scalars(select(Template).where(Template.code.like("FKP-%")))}
    assert set(templates) == {"FKP-USK-2024-SKRIPSI", "FKP-USK-2024-PROPOSAL", "FKP-USK-2024-TESIS"}
    assert all(t.scope_type == ScopeType.faculty and t.scope_id == g.scope_id for t in templates.values())
    assert templates["FKP-USK-2024-SKRIPSI"].name == "Template Tugas Akhir - Fakultas Kelautan dan Perikanan - Universitas Syiah Kuala"
    assert any("template FKP-USK-2024-SKRIPSI" in x for x in log)
    assert seed_fkp(db) == []  # idempoten


def test_seed_syncs_template_name(db):
    seed_org(db, json.loads(ORG_SEED.read_text(encoding="utf-8")))
    seed_fkp(db)
    t = db.scalar(select(Template).where(Template.code == "FKP-USK-2024-PROPOSAL"))
    t.name = "Proposal Skripsi (S1) — nama lama"
    db.flush()
    assert seed_fkp(db) == [f"nama template {t.code}: Template Tugas Akhir - Fakultas Kelautan dan Perikanan - "
                            "Universitas Syiah Kuala"]


def test_fkp_template_library_matches_seed():
    seed = json.loads(FKP_SEED_FILE.read_text(encoding="utf-8"))
    snaps = [json.loads((REPO_ROOT / f).read_text(encoding="utf-8")) for f in seed["template_files"]]
    assert len(snaps) == 3 and all(s["rules"] == snaps[0]["rules"] for s in snaps)  # semua merujuk aturan yang sama
    assert {s["template"]["document_type"] for s in snaps} == {"undergraduate_thesis", "undergraduate_thesis_proposal",
                                                                "masters_thesis"}
    assert all(f.startswith("template-library/fakultas-kelautan-dan-perikanan/") for f in seed["template_files"])
    assert all(s["template"]["study_program"] is None and s["template"]["name"].startswith("Template ") for s in snaps)


def test_guideline_list_reports_authoring_progress(admin_client, db):
    seed_org(db, json.loads(ORG_SEED.read_text(encoding="utf-8")))
    seed_fkp(db)
    db.commit()
    r = admin_client.get("/api/v1/admin/guidelines", headers=csrf_headers(admin_client))
    assert r.status_code == 200, r.text
    fkp = next(g for g in r.json() if g["code"] == "FKP-USK")
    p = fkp["progress"]
    assert p["required_total"] >= 70 and p["required_filled"] == p["required_total"]
    assert p["required_approved"] == 0 and p["source_count"] == 0
    names = {t["name"].split(" - ")[0] for t in p["templates"]}
    assert names == {"Template Tugas Akhir", "Template Tugas Akhir Magister"}
    assert all(t["status"] == "draft" for t in p["templates"])
    v = db.get(TemplateVersion, p["templates"][0]["version_id"])
    assert v is not None
