"""Pedoman & template Fakultas Teknik USK: template umum fakultas + template prodi yang punya panduan sendiri."""

import json

from sqlalchemy import func, select

from app.cli import SEED_FILE as ORG_SEED
from app.cli import seed_org
from app.core.enums import RuleStatus, ScopeType
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.org.models import StudyProgram
from app.modules.templates.models import Template
from app.seed_fmipa import FT_SEED_FILES, REPO_ROOT, seed_ft

PRODI = {
    "FT-USK-TI": ("Teknik Industri", {"FT-USK-2020-SKRIPSI-TI", "FT-USK-2020-PROPOSAL-TI"}),
    "FT-USK-TK": ("Teknik Komputer", {"FT-USK-2018-SKRIPSI-TK", "FT-USK-2018-PROPOSAL-TK"}),
    "FT-USK-TM": ("Teknik Mesin", {"FT-USK-2020-TGA-TM", "FT-USK-2020-PROPOSAL-TM"}),
    "FT-USK-D3TL": ("Teknik Listrik", {"FT-USK-2022-LAPORAN-D3TL"}),
}


def _value(db, guideline: Guideline, key: str):
    return db.scalar(select(GuidelineRule.candidate_value).where(GuidelineRule.guideline_id == guideline.id,
                                                                GuidelineRule.rule_key == key))


def test_seed_ft_creates_general_and_prodi_templates(db):
    seed_org(db, json.loads(ORG_SEED.read_text(encoding="utf-8")))
    log = seed_ft(db)
    by_code = {g.code: g for g in db.scalars(select(Guideline).where(Guideline.code.like("FT-%")))}
    assert set(by_code) == {"FT-USK", *PRODI}
    for g in by_code.values():
        rules = list(db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == g.id)))
        assert rules and all(r.status == RuleStatus.extracted and r.source_quote for r in rules)

    # Template umum: aturan yang paling umum (pedoman Teknik Komputer), cakupan fakultas, 7 isu
    umum = by_code["FT-USK"]
    assert umum.title == "Fakultas Teknik - Universitas Syiah Kuala"
    assert _value(db, umum, "citation.style") == "ieee"
    assert _value(db, umum, "pagination.main_matter_position") == "bottom_center"
    assert db.scalar(select(func.count()).select_from(GuidelineIssue).where(GuidelineIssue.guideline_id == umum.id)) == 7
    general = {t.code: t for t in db.scalars(select(Template).where(Template.code.in_(["FT-USK-2018-TA", "FT-USK-2018-PROPOSAL"])))}
    assert len(general) == 2
    assert all(t.scope_type == ScopeType.faculty and t.scope_id == umum.scope_id for t in general.values())
    assert general["FT-USK-2018-TA"].name == "Template Tugas Akhir - Fakultas Teknik - Universitas Syiah Kuala"

    # Template prodi: cakupan prodinya, nama memuat prodi
    for code, (prodi, template_codes) in PRODI.items():
        assert db.scalar(select(func.count()).select_from(GuidelineIssue)
                         .where(GuidelineIssue.guideline_id == by_code[code].id)) == 6
        templates = list(db.scalars(select(Template).where(Template.code.in_(template_codes))))
        assert {t.code for t in templates} == template_codes
        for t in templates:
            assert t.scope_type == ScopeType.study_program and db.get(StudyProgram, t.scope_id).name == prodi
            assert f"{prodi} - Fakultas Teknik - " in t.name
    # Perbedaan inti antarprodi tetap utuh
    assert _value(db, by_code["FT-USK-TI"], "citation.style") == "apa"
    assert _value(db, by_code["FT-USK-D3TL"], "citation.style") == "authoryear"
    assert _value(db, by_code["FT-USK-TM"], "page.margin_top") == {"amount": 4, "unit": "cm"}
    assert _value(db, by_code["FT-USK-TM"], "pagination.main_matter_position") == "top_right"
    assert any("template FT-USK-2022-LAPORAN-D3TL" in x for x in log)
    assert seed_ft(db) == []  # idempoten


def test_ft_template_library_matches_seed():
    for seed_file in FT_SEED_FILES:
        seed = json.loads(seed_file.read_text(encoding="utf-8"))
        snaps = [json.loads((REPO_ROOT / f).read_text(encoding="utf-8")) for f in seed["template_files"]]
        assert all(s["rules"] == snaps[0]["rules"] for s in snaps)  # satu pedoman, satu set aturan
        assert all(f.startswith("template-library/fakultas-teknik/") for f in seed["template_files"])
        assert {s["template"]["guideline"]["id"] for s in snaps} == {seed["guideline"]["code"]}
        assert all(s["template"]["name"].startswith("Template ") for s in snaps)
        issue_codes = {i["code"] for i in seed["issues"]}
        for key, rule in snaps[0]["rules"].items():
            note = rule["source"]["note"] or ""
            if "ISU " in note:
                assert note.split("ISU ")[1].split(":")[0] in issue_codes, (seed_file.parent.name, key)
        if seed["guideline"]["code"] == "FT-USK":
            # Template umum: teks khusus Teknik Komputer diganti data dokumen agar berlaku untuk semua prodi
            assert all(s["template"]["study_program"] is None for s in snaps)
            text = json.dumps([s["structure"] for s in snaps], ensure_ascii=False)
            assert "Teknik Elektro" not in text and "Teknik Komputer" not in text
