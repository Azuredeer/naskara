import copy
import json
from pathlib import Path

import pytest

from uskcore.document import document_schema_version, validate_complete, validate_draft
from uskcore.mathguard import MathError, check_math

REPO = Path(__file__).resolve().parents[3]
DOC = json.loads((REPO / "fixtures/dummy/document-fmipa.json").read_text(encoding="utf-8"))
TPL = json.loads((REPO / "template-library/fakultas-matematika-dan-ilmu-pengetahuan-alam/laporan-ta-empiris.json").read_text(encoding="utf-8"))
REFS = {r["id"] for r in json.loads((REPO / "fixtures/dummy/references-fmipa.json").read_text(encoding="utf-8"))}
ASSETS = {"ASSET-001"}


def doc():
    return copy.deepcopy(DOC)


def chapter(d, key):
    return next(s for s in d["sections"] if s["section_key"] == key)


def test_version():
    assert document_schema_version() == "1.0.0"


def test_fixture_complete_without_errors():
    r = validate_complete(doc(), TPL, asset_ids=ASSETS, reference_ids=REFS)
    assert r.errors == [] and r.warnings == []


def test_draft_allows_incomplete_document():
    d = doc()
    d["sections"] = [s for s in d["sections"] if s["section_key"] != "chapter_5"]
    d["metadata"]["dean"] = None
    assert validate_draft(d, TPL, asset_ids=ASSETS, reference_ids=REFS).ok
    full = validate_complete(d, TPL, asset_ids=ASSETS, reference_ids=REFS)
    assert any("chapter_5" in e or "KESIMPULAN" in e for e in full.errors)
    assert any("dean.name" in e for e in full.errors)


def test_draft_rejects_unknown_asset_and_reference():
    r = validate_draft(doc(), TPL, asset_ids=set(), reference_ids=set())
    assert any("ASSET-001" in e for e in r.errors) and any("sitasi" in e for e in r.errors)


def test_draft_rejects_unsafe_equation():
    d = doc()
    chapter(d, "chapter_2")["content"]["content"].append(
        {"type": "equation", "attrs": {"id": "eq-bad", "latex_math": r"\input{/etc/passwd}"}})
    assert any("eq-bad" in e for e in validate_draft(d, TPL, asset_ids=ASSETS, reference_ids=REFS).errors)


def test_draft_rejects_duplicate_ids_and_unknown_section():
    d = doc()
    d["sections"][1]["id"] = d["sections"][0]["id"]
    d["sections"].append({"id": "x1", "section_key": "toc", "content": {"type": "doc", "content": []}})
    errs = validate_draft(d, TPL, asset_ids=ASSETS, reference_ids=REFS).errors
    assert any("duplikat" in e for e in errs) and any("'toc'" in e for e in errs)


def test_raw_html_node_rejected_by_schema():
    d = doc()
    chapter(d, "chapter_1")["content"]["content"].append({"type": "html", "attrs": {"id": "h"}, "content": []})
    assert any(e.startswith("document:") for e in validate_draft(d, TPL, asset_ids=ASSETS, reference_ids=REFS).errors)


def test_empty_heading_allowed_in_draft_but_not_complete():
    d = doc()
    chapter(d, "chapter_1")["content"]["content"].append({"type": "heading", "attrs": {"id": "h-empty", "level": 1}})
    assert validate_draft(d, TPL, asset_ids=ASSETS, reference_ids=REFS).ok
    assert any("h-empty" in e for e in validate_complete(d, TPL, asset_ids=ASSETS, reference_ids=REFS).errors)


@pytest.mark.parametrize("src", [r"\frac{a}{b}", r"x^2 + \alpha"])
def test_mathguard_ok(src):
    check_math(src)


@pytest.mark.parametrize("src", [r"\write18{rm}", "^^5cinput", r"\begin{x}", "a}"])
def test_mathguard_rejects(src):
    with pytest.raises(MathError):
        check_math(src)


def test_warnings_for_empty_section_and_trailing_period():
    d = doc()
    chapter(d, "chapter_5")["content"]["content"] = []
    chapter(d, "chapter_3")["content"]["content"][-1]["attrs"]["caption"] = "Diagram alir."
    r = validate_complete(d, TPL, asset_ids=ASSETS, reference_ids=REFS)
    assert any("masih kosong" in x for x in r.warnings) and any("titik" in x for x in r.warnings)


def test_issues_carry_section_and_node_location():
    d = doc()
    ch1 = chapter(d, "chapter_1")
    ch1["content"]["content"].append({"type": "heading", "attrs": {"id": "h-empty", "level": 1}})
    ch1["content"]["content"].append({"type": "heading", "attrs": {"id": "h-dot", "level": 1},
                                      "content": [{"type": "text", "text": "Akhir titik."}]})
    r = validate_complete(d, TPL, asset_ids=ASSETS, reference_ids=REFS)
    by_node = {i["node_id"]: i for i in r.issues if i["node_id"]}
    assert by_node["h-empty"] == {"severity": "error", "message": next(e for e in r.errors if "h-empty" in e),
                                  "section_id": ch1["id"], "node_id": "h-empty"}
    assert by_node["h-dot"]["severity"] == "warning" and by_node["h-dot"]["section_id"] == ch1["id"]
    # issues = errors + warnings, tidak ada yang hilang
    assert len(r.issues) == len(r.errors) + len(r.warnings)


def test_per_section_validation_matches_full_schema_and_cache_never_hides_errors():
    from uskcore.document import _validator, schema_errors

    d = doc()
    assert schema_errors(d) == [] and schema_errors(d) == []  # kedua kali dari cache
    idx = d["sections"].index(chapter(d, "chapter_1"))
    chapter(d, "chapter_1")["content"]["content"].append({"type": "html", "attrs": {"id": "h"}, "content": []})
    d["metadata"]["unknown_field_xyz"] = 1
    errs = schema_errors(d)
    full = list(_validator().iter_errors(d))
    assert len(errs) == len(full) and errs  # jumlah dan lokasi sama dengan validasi utuh
    assert any(e.startswith(f"sections/{idx}/content/content/") for e in errs)
    assert schema_errors(d) == errs  # section rusak tidak pernah masuk cache
