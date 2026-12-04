"""JSON Schema + validasi semantik dokumen dan template."""

import pytest

from awpoc.validate import validate_document, validate_template
from conftest import chapter


def doc_errors(document, template, references, assets):
    return validate_document(document, template, references, assets).errors


def test_fixtures_valid(document, template_a, template_b, references, assets):
    assert validate_template(template_a).ok
    assert validate_template(template_b).ok
    assert doc_errors(document, template_a, references, assets) == []
    assert doc_errors(document, template_b, references, assets) == []


# --- dokumen ----------------------------------------------------------------

@pytest.mark.parametrize("bad_node", [
    {"type": "raw_latex", "attrs": {"id": "x"}, "content": "\\input{x}"},
    {"type": "html", "attrs": {"id": "x"}, "html": "<script>"},
    {"type": "paragraph", "attrs": {"id": "bad id with spaces"}},
    {"type": "paragraph", "attrs": {"id": "p", "style": "color:red"}},
    {"type": "heading", "attrs": {"id": "h", "level": 4}, "content": []},
    {"type": "table_cell", "content": []},
])
def test_rejects_unknown_or_malformed_nodes(document, template_a, references, assets, bad_node):
    chapter(document)["content"]["content"].append(bad_node)
    assert doc_errors(document, template_a, references, assets)


def test_rejects_unknown_mark(document, template_a, references, assets):
    chapter(document)["content"]["content"].append(
        {"type": "paragraph", "attrs": {"id": "pm"}, "content": [
            {"type": "text", "text": "x", "marks": [{"type": "color"}]}]})
    assert doc_errors(document, template_a, references, assets)


def test_section_key_must_exist_in_template(document, template_a, references, assets):
    document["sections"][1]["section_key"] = "bab_karangan"
    errs = doc_errors(document, template_a, references, assets)
    assert any("bab_karangan" in e for e in errs)


def test_generated_section_cannot_be_edited(document, template_a, references, assets):
    document["sections"][1]["section_key"] = "toc"
    assert any("tidak dapat diedit" in e for e in doc_errors(document, template_a, references, assets))


def test_required_section_missing(document, template_a, references, assets):
    document["sections"] = [s for s in document["sections"] if s["section_key"] != "abstract"]
    assert any("wajib 'abstract'" in e for e in doc_errors(document, template_a, references, assets))


def test_section_order_follows_template(document, template_a, references, assets):
    document["sections"].reverse()
    assert any("urutan" in e for e in doc_errors(document, template_a, references, assets))


def test_duplicate_ids(document, template_a, references, assets):
    chapter(document)["content"]["content"].append(
        {"type": "paragraph", "attrs": {"id": "p-1"}, "content": [{"type": "text", "text": "dup"}]})
    assert any("duplikat 'p-1'" in e for e in doc_errors(document, template_a, references, assets))


def test_dangling_cross_ref(document, template_a, references, assets):
    chapter(document)["content"]["content"].append(
        {"type": "paragraph", "attrs": {"id": "px"}, "content": [
            {"type": "cross_ref", "attrs": {"target_id": "fig-tidak-ada"}}]})
    assert any("fig-tidak-ada" in e for e in doc_errors(document, template_a, references, assets))


def test_cross_ref_to_unnumbered_equation_rejected(document, template_a, references, assets):
    chapter(document)["content"]["content"].append(
        {"type": "paragraph", "attrs": {"id": "px"}, "content": [
            {"type": "cross_ref", "attrs": {"target_id": "eq-2"}}]})
    assert doc_errors(document, template_a, references, assets)


def test_unknown_citation(document, template_a, references, assets):
    chapter(document)["content"]["content"].append(
        {"type": "paragraph", "attrs": {"id": "px"}, "content": [
            {"type": "citation", "attrs": {"reference_ids": ["ref-hilang"]}}]})
    assert any("ref-hilang" in e for e in doc_errors(document, template_a, references, assets))


def test_missing_asset(document, template_a, references, assets):
    chapter(document, 1)["content"]["content"].append(
        {"type": "figure", "attrs": {"id": "fig-x", "asset_id": "ASSET-404", "caption": "x"}})
    assert any("ASSET-404" in e for e in doc_errors(document, template_a, references, assets))


def test_fake_image_rejected(document, template_a, references, tmp_path):
    (tmp_path / "ASSET-001.png").write_bytes(b"%!PS-Adobe bukan png")
    errs = doc_errors(document, template_a, references, tmp_path)
    assert any("bukan gambar" in e for e in errs)


def test_unsafe_equation_rejected(document, template_a, references, assets):
    chapter(document, 1)["content"]["content"].append(
        {"type": "equation", "attrs": {"id": "eq-x", "latex_math": "\\input{/etc/passwd}"}})
    assert any("eq-x" in e for e in doc_errors(document, template_a, references, assets))


def test_bad_reference_url_rejected(document, template_a, references, assets):
    references[3]["url"] = "https://example.org/}\\input{x}"
    assert doc_errors(document, template_a, references, assets)


# --- template ---------------------------------------------------------------

def test_unregistered_rule_rejected(template_a):
    template_a["rules"]["page.watermark"] = {"value": "x", "status": "dummy", "source": None}
    assert any("tidak terdaftar" in e for e in validate_template(template_a).errors)


@pytest.mark.parametrize("key,value", [
    ("page.margin_left", {"amount": 4, "unit": "inch"}),
    ("page.margin_left", {"amount": 50, "unit": "cm"}),
    ("typography.font_family", "Comic Sans MS"),
    ("typography.line_spacing", "1.5"),
    ("citation.style", "chicago-karangan"),
    ("heading.numbering_depth", 1.5),
])
def test_rule_value_must_match_registry(template_a, key, value):
    template_a["rules"][key]["value"] = value
    assert validate_template(template_a).errors


def test_unknown_value_blocks_rendering(template_a):
    template_a["rules"]["page.margin_top"]["value"] = None
    template_a["rules"]["page.margin_top"]["status"] = "unknown"
    assert any("page.margin_top" in e for e in validate_template(template_a).errors)
