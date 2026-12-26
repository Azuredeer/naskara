"""Pedoman & template Fakultas Pertanian USK 2021: Diploma/Sarjana dan Magister dalam satu folder fakultas."""

import json
import re

from sqlalchemy import func, select
from uskcore.options import apply_options
from uskcore.validate import validate_template

from app.cli import SEED_FILE as ORG_SEED
from app.cli import seed_org
from app.core.enums import RuleStatus, ScopeType
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule
from app.modules.templates.models import Template
from app.seed_fmipa import FP_SEED_FILE, REPO_ROOT, seed_fp

LIB = REPO_ROOT / "template-library" / "fakultas-pertanian"


def test_seed_fp_creates_rules_issues_and_two_templates(db):
    seed_org(db, json.loads(ORG_SEED.read_text(encoding="utf-8")))
    log = seed_fp(db)
    g = db.scalar(select(Guideline).where(Guideline.code == "FP-USK"))
    assert g is not None and g.printed_page_offset == 10 and g.page_count == 56
    by_key = {r.rule_key: r for r in db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == g.id))}
    assert by_key["page.margin_left"].candidate_value == {"amount": 3, "unit": "cm"}
    assert by_key["page.margin_right"].candidate_value == {"amount": 2.5, "unit": "cm"}
    assert by_key["heading.chapter.number_style"].candidate_value == "roman_upper"
    assert by_key["numbering.float_scope"].candidate_value == "continuous"
    assert by_key["citation.style"].candidate_value == "authoryear"
    assert by_key["pagination.main_matter_position"].candidate_value == "top_right"
    assert all(r.status == RuleStatus.extracted and r.source_quote for r in by_key.values())
    assert db.scalar(select(func.count()).select_from(GuidelineIssue).where(GuidelineIssue.guideline_id == g.id)) == 6
    templates = {t.code: t for t in db.scalars(select(Template).where(Template.code.like("FP-%")))}
    assert set(templates) == {"FP-USK-2021-TA", "FP-USK-2021-TESIS"}
    assert all(t.scope_type == ScopeType.faculty and t.scope_id == g.scope_id for t in templates.values())
    assert templates["FP-USK-2021-TESIS"].name == "Template Tugas Akhir Magister - Fakultas Pertanian - Universitas Syiah Kuala"
    assert any("template FP-USK-2021-TA" in x for x in log)
    assert seed_fp(db) == []  # idempoten


def test_fp_templates_and_format_options():
    seed = json.loads(FP_SEED_FILE.read_text(encoding="utf-8"))
    snaps = {f.split("/")[-1]: json.loads((REPO_ROOT / f).read_text(encoding="utf-8")) for f in seed["template_files"]}
    assert set(snaps) == {"tugas-akhir.json", "tesis.json"}
    for snap in snaps.values():
        report = validate_template(snap)
        assert report.ok, report.errors
        assert snap["rules"] == snaps["tugas-akhir.json"]["rules"]
    issue_codes = {i["code"] for i in seed["issues"]}
    notes = [r["source"]["note"] or "" for r in snaps["tugas-akhir.json"]["rules"].values()]
    assert all(code in issue_codes for n in notes for code in re.findall(r"FP-I\d+", n))

    ta = snaps["tugas-akhir.json"]
    cover = lambda t: next(s for s in t["structure"] if s["key"] == "title_page")["params"]["doc_type"]  # noqa: E731
    bab3 = lambda t: next(s for s in t["structure"] if s["key"] == "chapter_3")["default_headings"]  # noqa: E731
    assert cover(apply_options(ta, None)) == "SKRIPSI"
    assert bab3(apply_options(ta, None))[1] == "Alat dan Bahan"   # eksakta (bawaan)
    d3_non = apply_options(ta, {"metadata": {"format_options": {"jenjang": "diploma", "bidang_penelitian": "non_eksakta"}}})
    assert cover(d3_non) == "TUGAS AKHIR"                         # jenjang tetap berlaku setelah susunan diganti
    assert bab3(d3_non)[1] == "Objek dan Ruang Lingkup Penelitian"
    assert cover(snaps["tesis.json"]) == "TESIS" and snaps["tesis.json"]["template"]["document_type"] == "masters_thesis"


def test_every_faculty_folder_has_a_masters_template():
    """Setiap folder fakultas: template Diploma/Sarjana + template Magister (Tesis)."""
    for folder in sorted(p for p in (REPO_ROOT / "template-library").iterdir() if p.is_dir()):
        snaps = [json.loads(f.read_text(encoding="utf-8")) for f in folder.glob("*.json")]
        types = {s["template"]["document_type"] for s in snaps}
        assert {"undergraduate_thesis", "masters_thesis"} <= types, folder.name
        tesis = json.loads((folder / "tesis.json").read_text(encoding="utf-8"))
        assert tesis["template"]["name"].startswith("Template Tugas Akhir Magister - ")
        assert validate_template(tesis).ok, (folder.name, validate_template(tesis).errors)
        text = json.dumps([s.get("params") for s in tesis["structure"]], ensure_ascii=False)
        assert "SKRIPSI" not in text and "Sarjana" not in text, folder.name
