import pytest
from sqlalchemy import func, select

from app.modules.audit.models import AuditLog
from app.modules.templates.models import TemplateVersionRule
from tests.m3 import build_world, login, rule_by_key

API = "/api/v1/admin"


@pytest.fixture
def w(db):
    return build_world(db)


def test_seed_counts_visible_to_scoped_roles(client, w):
    login(client, w.admin)
    [g] = client.get(f"{API}/guidelines").json()
    assert g["code"] == "FMIPA-USK-2024" and g["rule_counts"] == {"extracted": 85} and g["open_issues"] == 14
    rules = client.get(f"{API}/guidelines/{g['id']}/rules").json()
    r = next(x for x in rules if x["rule_key"] == "page.margin_left")
    assert r["code"].startswith("FMIPA-USK-2024-R") and r["source_page"] == 50
    assert r["candidate_value"] == {"amount": 3.5, "unit": "cm"} and r["extraction_method"] == "ai_assisted"
    issues = client.get(f"{API}/guidelines/{g['id']}/issues").json()
    assert [i["code"] for i in issues][:3] == ["K1", "K2", "K3"] and issues[-1]["code"] == "K14"  # K14: template Magister
    assert all(i["status"] == "provisional" for i in issues)


def test_other_scopes_cannot_see(client, w):
    login(client, w.outsider)
    assert client.get(f"{API}/guidelines").json() == []
    assert client.get(f"{API}/guidelines/{w.guideline.id}/rules").status_code == 403
    login(client, w.student)
    assert client.get(f"{API}/guidelines/{w.guideline.id}").status_code == 403


def test_verify_then_approve(client, w, db):
    rid = rule_by_key(db, "page.margin_left").id
    login(client, w.admin)
    assert client.post(f"{API}/guideline-rules/{rid}/decision", json={"action": "verify"}).status_code == 403
    login(client, w.approver)
    r = client.post(f"{API}/guideline-rules/{rid}/decision", json={"action": "verify"}).json()
    assert r["status"] == "verified" and r["verified_by"] == str(w.approver.id)
    r = client.post(f"{API}/guideline-rules/{rid}/decision", json={"action": "approve"}).json()
    assert r["status"] == "approved" and r["approved_by"] == str(w.approver.id)
    again = client.post(f"{API}/guideline-rules/{rid}/decision", json={"action": "verify"})
    assert again.status_code == 409
    actions = db.scalars(select(AuditLog.action).where(AuditLog.entity_id == rid)).all()
    assert actions == ["guideline_rule.verify", "guideline_rule.approve"]


def test_role_based_verification_allows_same_person(client, w, db):
    """Keputusan PO 2026-12-04: verifikasi cukup berdasarkan peran (tanpa aturan empat mata)."""
    login(client, w.approver)
    r = client.post(f"{API}/guidelines/{w.guideline.id}/rules", json={
        "rule_key": "abstract.max_words", "candidate_value": 300, "source_page": 46, "source_quote": "uji"})
    assert r.status_code == 403  # menambah aturan = peran template_admin
    from app.core.enums import AppRole
    from app.modules.access import service as access
    access.grant(db, user_id=w.approver.id, role=AppRole.template_admin,
                 scope=access.Scope(w.guideline.scope_type, w.guideline.scope_id), granted_by=None)
    db.commit()
    r = client.post(f"{API}/guidelines/{w.guideline.id}/rules", json={
        "rule_key": "abstract.max_words", "candidate_value": 300, "source_page": 46, "source_quote": "uji"}).json()
    assert r["code"] == "FMIPA-USK-2024-R086" and r["status"] == "extracted"
    ok = client.post(f"{API}/guideline-rules/{r['id']}/decision", json={"action": "approve"})
    assert ok.status_code == 200 and ok.json()["status"] == "approved"


def test_bulk_approve_all_skips_unfound_quotes(client, w, db):
    """Setujui semua: satu permintaan, hanya approver; aturan berkutipan tak ditemukan dilewati; audit per aturan."""
    url = f"{API}/guidelines/{w.guideline.id}/rules/decision"
    login(client, w.admin)
    assert client.post(url, json={"action": "approve"}).status_code == 403
    bad = rule_by_key(db, "page.margin_top")
    bad.quote_check = "not_found"
    verified = rule_by_key(db, "page.margin_left")
    db.flush()
    login(client, w.approver)
    client.post(f"{API}/guideline-rules/{verified.id}/decision", json={"action": "verify"})
    r = client.post(url, json={"action": "approve"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["processed"] == 84 and [x["code"] for x in out["skipped"]] == [bad.code]
    counts = client.get(f"{API}/guidelines").json()[0]["rule_counts"]
    assert counts == {"approved": 84, "extracted": 1}
    assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "guideline_rule.approve")) == 84
    assert db.scalar(select(AuditLog).where(AuditLog.action == "guideline.rules_bulk_approve")) is not None
    # Rule yang terverifikasi oleh orang lain tetap mencatat verifikator aslinya; sekali lagi = tidak ada yang diproses
    again = client.post(url, json={"action": "approve"}).json()
    assert again["processed"] == 0 and len(again["skipped"]) == 1


def test_bulk_verify_selected_only(client, w, db):
    a, b = rule_by_key(db, "page.margin_top"), rule_by_key(db, "page.margin_left")
    login(client, w.approver)
    out = client.post(f"{API}/guidelines/{w.guideline.id}/rules/decision",
                      json={"action": "verify", "rule_ids": [str(a.id), str(b.id)]}).json()
    assert out == {"processed": 2, "skipped": []}
    db.refresh(a)
    assert a.status.value == "verified"
    assert client.get(f"{API}/guidelines").json()[0]["rule_counts"] == {"verified": 2, "extracted": 83}


def test_edit_value_resets_review_and_syncs_draft(client, w, db):
    gr = rule_by_key(db, "page.margin_left")
    login(client, w.approver)
    client.post(f"{API}/guideline-rules/{gr.id}/decision", json={"action": "approve"})
    row = db.scalar(select(TemplateVersionRule).where(TemplateVersionRule.guideline_rule_id == gr.id))
    db.refresh(row)
    assert row.status.value == "approved"  # draft ikut tersinkron

    login(client, w.admin)
    r = client.patch(f"{API}/guideline-rules/{gr.id}", json={"candidate_value": {"amount": 4, "unit": "cm"}}).json()
    assert r["status"] == "extracted" and r["verified_by"] is None and r["approved_by"] is None
    db.refresh(row)
    assert row.value == {"amount": 4, "unit": "cm"} and row.status.value == "extracted"

    note_only = client.patch(f"{API}/guideline-rules/{gr.id}", json={"note": "catatan saja"}).json()
    assert note_only["status"] == "extracted" and note_only["candidate_value"] == {"amount": 4, "unit": "cm"}


def test_invalid_value_rejected(client, w, db):
    gr = rule_by_key(db, "page.margin_left")
    login(client, w.admin)
    r = client.patch(f"{API}/guideline-rules/{gr.id}", json={"candidate_value": {"amount": 20, "unit": "cm"}})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_rule_value"
    r = client.post(f"{API}/guidelines/{w.guideline.id}/rules", json={"rule_key": "tidak.ada", "candidate_value": 1})
    assert r.status_code == 422


def test_reject_requires_note(client, w, db):
    gr = rule_by_key(db, "typography.font_family")
    login(client, w.approver)
    assert client.post(f"{API}/guideline-rules/{gr.id}/decision", json={"action": "reject"}).status_code == 422
    r = client.post(f"{API}/guideline-rules/{gr.id}/decision",
                    json={"action": "reject", "note": "Perlu persetujuan font (K10)"}).json()
    assert r["status"] == "extracted" and "K10" in r["note"]


def test_issue_decision(client, w):
    login(client, w.approver)
    issues = client.get(f"{API}/guidelines/{w.guideline.id}/issues").json()
    k10 = next(i for i in issues if i["code"] == "K10")
    r = client.post(f"{API}/guideline-issues/{k10['id']}/decision",
                    json={"decision": "Koordinator TA setuju TeX Gyre Termes", "status": "resolved"}).json()
    assert r["status"] == "resolved" and r["decided_by"] == str(w.approver.id)
    [g] = client.get(f"{API}/guidelines").json()
    assert g["open_issues"] == 13


def test_rule_registry_endpoint(client, w):
    login(client, w.student)
    reg = client.get("/api/v1/templates/rule-registry").json()
    assert reg["registry_version"] == "0.3.0" and reg["rules"]["page.margin_left"]["type"] == "length"


def test_people_lookup_staff_only(client, w):
    ids = f"{w.approver.id},{w.admin.id}"
    login(client, w.admin)
    names = {p["display_name"] for p in client.get(f"{API}/people", params={"ids": ids}).json()}
    assert names == {"approver", "admin"}
    assert client.get(f"{API}/people", params={"ids": "bukan-uuid"}).status_code == 422
    login(client, w.student)
    assert client.get(f"{API}/people", params={"ids": ids}).status_code == 403
