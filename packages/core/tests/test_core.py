import copy
import json
from pathlib import Path

import pytest

from uskcore.canonical import content_hash
from uskcore.publish import publish_blockers
from uskcore.resolve import ChildRule, Parent, resolve
from uskcore.validate import check_rule_value, registry_version, template_schema_version, validate_template

REPO = Path(__file__).resolve().parents[3]
FMIPA = REPO / "template-library" / "fakultas-matematika-dan-ilmu-pengetahuan-alam" / "laporan-ta-empiris.json"
DUMMY_A = REPO / "fixtures" / "dummy" / "template-a.json"


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def approved(snapshot):
    s = copy.deepcopy(snapshot)
    for r in s["rules"].values():
        r["status"] = "approved"
    return s


def test_versions():
    assert registry_version() == "0.3.0" and template_schema_version() == "1.0.0"


def test_layout_pack_accepts_compatible_version_only():
    """Template terbit pada basic 0.2.0 tetap sah di pack 0.3.0 (compatible_versions); versi lain ditolak."""
    snap = load(FMIPA)
    for version, ok in (("0.2.0", True), ("0.3.0", True), ("0.1.0", False)):
        snap["template"]["layout_pack"]["version"] = version
        errors = validate_template(snap).errors
        assert (not any("versi layout pack" in e for e in errors)) is ok, (version, errors)


@pytest.mark.parametrize("path", [FMIPA, DUMMY_A])
def test_library_templates_renderable(path):
    assert validate_template(load(path)).errors == []


def test_fmipa_blocked_until_approved():
    snap = load(FMIPA)
    blockers = publish_blockers(snap)
    assert blockers and all("extracted" in b for b in blockers)
    assert publish_blockers(approved(snap)) == []


def test_dummy_blocked_in_production_only():
    snap = approved(load(DUMMY_A))
    assert any("DUMMY" in b for b in publish_blockers(snap, "production"))
    assert not any("DUMMY" in b for b in publish_blockers(snap, "development"))


def test_optional_rule_without_source_blocks():
    snap = approved(load(FMIPA))
    key = next(k for k, r in snap["rules"].items() if k == "abstract.max_words")
    snap["rules"][key]["source"] = None
    assert any("abstract.max_words" in b for b in publish_blockers(snap))


@pytest.mark.parametrize("key,value,ok", [
    ("page.margin_left", {"amount": 35, "unit": "mm"}, True),
    ("page.margin_left", {"amount": 9, "unit": "cm"}, False),
    ("page.margin_left", {"amount": 3, "unit": "pt"}, False),
    ("page.margin_left", {"amount": True, "unit": "cm"}, False),
    ("typography.line_spacing", True, False),
    ("page.paper_size", "A4", True),
    ("page.paper_size", "A5", False),
    ("tidak.ada", 1, False),
    ("page.paper_size", None, True),
])
def test_check_rule_value(key, value, ok):
    assert (check_rule_value(key, value) is None) == ok


def test_missing_layout_pack():
    snap = load(FMIPA)
    snap["template"]["layout_pack"] = {"name": "tidak_ada", "version": "1.0.0"}
    assert any("tidak ditemukan" in e for e in validate_template(snap).errors)


def test_content_hash_ignores_key_order():
    assert content_hash({"a": 1, "b": [1, 2]}) == content_hash({"b": [1, 2], "a": 1})
    assert content_hash({"a": 1}) != content_hash({"a": 2})


# --- resolve -------------------------------------------------------------------

def _r(value, gid="G-R001"):
    return {"value": value, "status": "approved", "source": {"guideline_rule_id": gid}}


BASE = {"rules": {"page.paper_size": _r("A4"), "page.margin_left": _r({"amount": 4, "unit": "cm"})},
        "structure": [{"key": "base", "kind": "generated", "source": "toc"}]}
FAC = {"rules": {"page.margin_left": {**_r({"amount": 3.5, "unit": "cm"}, "F-R1"),
                                      "source": {"guideline_rule_id": "F-R1", "inherited_from": None}}},
       "structure": [{"key": "fac", "kind": "generated", "source": "toc"}]}


def test_resolve_inherits_and_marks_origin():
    res = resolve({}, None, [Parent("USK@1.0.0", 0, BASE)])
    assert res.errors == []
    assert res.rules["page.paper_size"]["source"]["inherited_from"] == "USK@1.0.0"
    assert res.structure == BASE["structure"]


def test_resolve_parent_priority():
    res = resolve({}, None, [Parent("FAC@1.0.0", 10, FAC), Parent("USK@1.0.0", 0, BASE)])
    assert res.rules["page.margin_left"]["value"] == {"amount": 3.5, "unit": "cm"}
    assert res.trace["page.margin_left"]["from"] == "FAC@1.0.0"
    assert res.structure == BASE["structure"]  # struktur dari induk pertama yang diterapkan


def test_override_requires_reason():
    child = {"page.paper_size": ChildRule(_r("F4", "P-R1"))}
    assert resolve(child, BASE["structure"], [Parent("USK@1.0.0", 0, BASE)]).errors
    child["page.paper_size"].override_reason = "Prodi memakai F4 (SK Kaprodi)"
    res = resolve(child, BASE["structure"], [Parent("USK@1.0.0", 0, BASE)])
    assert res.errors == [] and res.rules["page.paper_size"]["value"] == "F4"
    assert res.trace["page.paper_size"]["overrides"] == "USK@1.0.0"


def test_same_value_restated_needs_no_reason():
    child = {"page.paper_size": ChildRule(_r("A4", "P-R1"))}
    assert resolve(child, None, [Parent("USK@1.0.0", 0, BASE)]).errors == []


def test_transitive_origin_kept():
    mid = resolve({}, None, [Parent("USK@1.0.0", 0, BASE)])
    res = resolve({}, None, [Parent("FMIPA@1.0.0", 0, {"rules": mid.rules, "structure": mid.structure})])
    assert res.rules["page.paper_size"]["source"]["inherited_from"] == "USK@1.0.0"
    assert res.trace["page.paper_size"] == {"from": "FMIPA@1.0.0", "origin": "USK@1.0.0"}


def test_no_structure_is_error():
    assert resolve({}, None, []).errors
