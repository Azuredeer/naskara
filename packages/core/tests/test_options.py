"""Pilihan format dokumen: definisi divalidasi, diterapkan berurutan, dan ikut gerbang publikasi."""

import copy
import json
from pathlib import Path

from uskcore.options import apply_options, for_document, option_problems
from uskcore.publish import publish_blockers
from uskcore.validate import validate_template

REPO = Path(__file__).resolve().parents[3]
BASE = json.loads((REPO / "template-library/fakultas-kedokteran-gigi/tugas-akhir.json").read_text(encoding="utf-8"))


def _rule(value, code="X-R001"):
    return {"value": value, "status": "approved",
            "source": {"guideline_rule_id": code, "page": 1, "quote": "q", "inherited_from": None, "note": None}}


def _with_options(*options) -> dict:
    t = copy.deepcopy(BASE)
    t["options"] = list(options)
    return t


MARGIN = {"key": "margin", "label": "Margin atas", "default": "biasa",
          "choices": [{"value": "biasa", "label": "3 cm"},
                      {"value": "lebar", "label": "4 cm", "rules": {"page.margin_top": _rule({"amount": 4, "unit": "cm"})},
                       "omit": ["abstract_en"], "params": {"title_page": {"doc_type": "TESIS"}}}]}


def _doc(**picked):
    return {"metadata": {"format_options": picked}, "sections": [{"id": "s1", "section_key": "abstract_en"}]}


def test_apply_overrides_rules_omits_sections_and_params():
    t = _with_options(MARGIN)
    assert validate_template(t).ok, validate_template(t).errors
    same = apply_options(t, _doc())
    assert same["rules"]["page.margin_top"]["value"] == {"amount": 3, "unit": "cm"}
    wide = apply_options(t, _doc(margin="lebar"))
    assert wide["rules"]["page.margin_top"]["value"] == {"amount": 4, "unit": "cm"}
    assert "abstract_en" not in {s["key"] for s in wide["structure"]}
    assert next(s for s in wide["structure"] if s["key"] == "title_page")["params"]["doc_type"] == "TESIS"
    assert BASE["rules"]["page.margin_top"]["value"] == {"amount": 3, "unit": "cm"}   # template asli tidak berubah
    applied, kept, dropped = for_document(t, _doc(margin="lebar"))
    assert [s["id"] for s in dropped] == ["s1"] and kept["sections"] == []
    assert apply_options(applied, _doc(margin="lebar")) == applied                       # idempoten


def test_invalid_option_definitions_are_reported():
    bad = copy.deepcopy(MARGIN)
    bad["default"] = "tidak_ada"
    bad["choices"][1]["omit"] = ["bagian_tidak_ada"]
    assert len(option_problems(_with_options(bad))) == 2
    out_of_range = copy.deepcopy(MARGIN)
    out_of_range["choices"][1]["rules"] = {"page.margin_top": _rule({"amount": 20, "unit": "cm"})}
    report = validate_template(_with_options(out_of_range))
    assert not report.ok and any("pilihan margin=lebar" in e for e in report.errors)


def test_option_rules_must_be_approved_and_sourced_to_publish():
    pending = copy.deepcopy(MARGIN)
    pending["choices"][1]["rules"]["page.margin_top"]["status"] = "extracted"
    problems = publish_blockers(_with_options(pending))
    assert any("Pilihan format 'margin=lebar': rule 'page.margin_top'" in p for p in problems)
