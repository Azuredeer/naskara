"""Gating publikasi template (ADR-004)."""

from awpoc.publish import publish_blockers


def approve_all(template):
    template["template"]["is_dummy"] = False
    for i, rule in enumerate(template["rules"].values()):
        rule["status"] = "approved"
        rule["source"] = {"guideline_rule_id": f"gr-{i}", "page": 1, "quote": "...", "inherited_from": None}
    return template


def test_dummy_template_cannot_be_published(template_a):
    problems = publish_blockers(template_a, "production")
    assert any("DUMMY" in p for p in problems)
    assert any("berstatus 'dummy'" in p for p in problems)


def test_fully_approved_template_can_be_published(template_a):
    assert publish_blockers(approve_all(template_a), "production") == []


def test_unknown_rule_blocks_publish(template_a):
    approve_all(template_a)
    template_a["rules"]["citation.style"].update(value=None, status="unknown")
    problems = publish_blockers(template_a)
    assert any("citation.style" in p and "unknown" in p for p in problems)


def test_missing_rule_blocks_publish(template_a):
    approve_all(template_a)
    del template_a["rules"]["typography.font_size"]
    assert any("typography.font_size" in p for p in publish_blockers(template_a))


def test_verified_but_not_approved_blocks_publish(template_a):
    approve_all(template_a)
    template_a["rules"]["page.margin_left"]["status"] = "verified"
    assert any("page.margin_left" in p for p in publish_blockers(template_a))


def test_missing_provenance_blocks_publish(template_a):
    approve_all(template_a)
    template_a["rules"]["page.margin_left"]["source"] = None
    assert any("provenance" in p and "page.margin_left" in p for p in publish_blockers(template_a))
