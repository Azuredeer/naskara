"""Pedoman & template Fakultas Teknik USK: satu template umum (D3/S1); format prodi dipilih di data dokumen."""

import json

from sqlalchemy import func, select
from uskcore.options import apply_options
from uskcore.validate import validate_template

from app.cli import SEED_FILE as ORG_SEED
from app.cli import seed_org
from app.core.enums import RuleStatus, ScopeType
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.templates.models import Template, TemplateVersion
from app.modules.templates.snapshot import build_snapshot
from app.seed_fmipa import FT_SEED_FILES, REPO_ROOT, seed_ft

PRODI = ("FT-USK-TI", "FT-USK-TK", "FT-USK-TM", "FT-USK-D3TL")
LIB = REPO_ROOT / "template-library" / "fakultas-teknik"


def _value(db, guideline: Guideline, key: str):
    return db.scalar(select(GuidelineRule.candidate_value).where(GuidelineRule.guideline_id == guideline.id,
                                                                GuidelineRule.rule_key == key))


def _doc(**options) -> dict:
    return {"metadata": {"format_options": options}}


def test_seed_ft_creates_one_general_template_with_prodi_formats(db):
    seed_org(db, json.loads(ORG_SEED.read_text(encoding="utf-8")))
    log = seed_ft(db)
    by_code = {g.code: g for g in db.scalars(select(Guideline).where(Guideline.code.like("FT-%")))}
    assert set(by_code) == {"FT-USK", *PRODI}
    for g in by_code.values():
        rules = list(db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == g.id)))
        assert rules and all(r.status == RuleStatus.extracted and r.source_quote for r in rules)

    umum = by_code["FT-USK"]
    assert _value(db, umum, "citation.style") == "ieee"
    assert db.scalar(select(func.count()).select_from(GuidelineIssue).where(GuidelineIssue.guideline_id == umum.id)) == 8
    # Hanya template umum; pedoman prodi tetap ada (aturan + isu) sebagai sumber pilihan format
    templates = {t.code: t for t in db.scalars(select(Template).where(Template.code.like("FT-%")))}
    assert set(templates) == {"FT-USK-2018-TA", "FT-USK-2018-PROPOSAL", "FT-USK-2018-TESIS"}
    assert all(t.scope_type == ScopeType.faculty and t.scope_id == umum.scope_id for t in templates.values())
    for code in PRODI:
        assert db.scalar(select(func.count()).select_from(GuidelineIssue)
                         .where(GuidelineIssue.guideline_id == by_code[code].id)) == 6
    assert _value(db, by_code["FT-USK-TI"], "citation.style") == "apa"
    assert _value(db, by_code["FT-USK-TM"], "page.margin_top") == {"amount": 4, "unit": "cm"}

    # Snapshot membawa pilihan format; status aturannya diambil dari aturan pedoman prodi
    v = db.scalar(select(TemplateVersion).where(TemplateVersion.template_id == templates["FT-USK-2018-TA"].id))
    built = build_snapshot(db, v)
    assert built.errors == []
    opts = {o["key"]: o for o in built.snapshot["options"]}
    assert set(opts) == {"format_prodi", "gaya_rujukan"}
    tm = next(c for c in opts["format_prodi"]["choices"] if c["value"] == "teknik_mesin")
    assert tm["rules"]["page.margin_top"]["source"]["guideline_rule_id"].startswith("FT-USK-TM-")
    assert tm["rules"]["page.margin_top"]["status"] == "extracted"
    assert validate_template(built.snapshot).ok
    assert any("template FT-USK-2018-TA@0.2.0" in x for x in log)
    assert seed_ft(db) == []  # idempoten


def test_ft_format_options_reproduce_prodi_guidelines():
    snap = json.loads((LIB / "tugas-akhir.json").read_text(encoding="utf-8"))
    assert snap["template"]["version"] == "0.2.0"
    report = validate_template(snap)
    assert report.ok, report.errors

    def rule(t, key):
        return t["rules"][key]["value"]

    umum = apply_options(snap, _doc())
    assert rule(umum, "citation.style") == "ieee" and rule(umum, "page.margin_top") == {"amount": 3, "unit": "cm"}
    tm = apply_options(snap, _doc(format_prodi="teknik_mesin"))
    assert rule(tm, "page.margin_top") == {"amount": 4, "unit": "cm"}
    assert rule(tm, "pagination.main_matter_position") == "top_right"
    assert "originality_statement" not in {s["key"] for s in tm["structure"]}
    ti = apply_options(snap, _doc(format_prodi="teknik_industri"))
    assert rule(ti, "citation.style") == "apa"
    assert ti["rules"]["citation.style"]["source"]["guideline_rule_id"].startswith("FT-USK-TI-")
    d3 = apply_options(snap, _doc(format_prodi="d3_teknik_listrik"))
    assert rule(d3, "citation.style") == "authoryear"
    assert "abstract_en" not in {s["key"] for s in d3["structure"]}
    # Gaya rujukan diterapkan setelah format prodi
    mixed = apply_options(snap, _doc(format_prodi="teknik_mesin", gaya_rujukan="apa"))
    assert rule(mixed, "citation.style") == "apa" and rule(mixed, "page.margin_top") == {"amount": 4, "unit": "cm"}
    # Pilihan tidak dikenal -> bawaan
    assert rule(apply_options(snap, _doc(format_prodi="tidak_ada")), "citation.style") == "ieee"


def test_ft_template_library_matches_seed():
    assert sorted(p.name for p in LIB.glob("*.json")) == ["proposal-tugas-akhir.json", "tesis.json", "tugas-akhir.json"]
    for seed_file in FT_SEED_FILES:
        seed = json.loads(seed_file.read_text(encoding="utf-8"))
        snaps = [json.loads((REPO_ROOT / f).read_text(encoding="utf-8")) for f in seed["template_files"]]
        rules = seed.get("rules") or snaps[0]["rules"]
        assert all(s["rules"] == rules for s in snaps)  # satu pedoman, satu set aturan
        issue_codes = {i["code"] for i in seed["issues"]}
        for key, rule in rules.items():
            note = rule["source"]["note"] or ""
            if "ISU " in note:
                assert note.split("ISU ")[1].split(":")[0] in issue_codes, (seed_file.parent.name, key)
        if seed["guideline"]["code"] == "FT-USK":
            assert all(s["template"]["study_program"] is None for s in snaps)
            text = json.dumps([s["structure"] for s in snaps], ensure_ascii=False)
            assert "Teknik Elektro" not in text and "Teknik Komputer" not in text
        else:
            assert seed["template_files"] == [] and seed["rules"]
