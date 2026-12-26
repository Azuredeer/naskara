import copy

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from uskcore.canonical import content_hash

from app.core.enums import AppRole, ScopeType
from app.modules.access import service as access
from app.modules.guidelines import schemas as gschemas
from app.modules.guidelines import service as gservice
from app.modules.templates.models import TemplateVersion
from tests.m3 import DUMMY_A, FMIPA_FILE, approve_all_rules, build_world, load, login, make_user, rule_by_key

API = "/api/v1/admin"


@pytest.fixture
def w(db):
    return build_world(db)


def V(w):
    return f"{API}/template-versions/{w.version.id}"


def _submit_review_publish(client, w, version_id=None):
    vid = version_id or w.version.id
    login(client, w.admin)
    r = client.post(f"{API}/template-versions/{vid}/submit")
    assert r.status_code == 200, r.text
    login(client, w.approver)
    r = client.post(f"{API}/template-versions/{vid}/reviews", json={"decision": "approve"})
    assert r.status_code == 201, r.text
    return client.post(f"{API}/template-versions/{vid}/publish")


# --- snapshot -------------------------------------------------------------------------------

def test_export_equals_library_file(client, w):
    """Seed -> DB -> snapshot harus identik dengan template di template-library (provenance utuh)."""
    login(client, w.admin)
    assert client.get(f"{V(w)}/snapshot").json() == load(FMIPA_FILE)


def test_version_detail_shows_provenance(client, w):
    login(client, w.approver)
    d = client.get(V(w)).json()
    assert len(d["rules"]) == 85 and len(d["structure"]) == 21
    m = next(r for r in d["rules"] if r["rule_key"] == "typography.font_family")
    assert m["guideline_rule_code"].startswith("FMIPA-USK-2024-R") and m["required"]
    assert m["note"].startswith("K10") and m["source_page"] == 50


def test_check_draft(client, w):
    login(client, w.admin)
    c = client.get(f"{V(w)}/check").json()
    assert c["renderable"] and not c["publishable"]
    assert c["render_errors"] == []
    assert any("page.margin_left" in b and "extracted" in b for b in c["publish_blockers"])


# --- alur kerja -----------------------------------------------------------------------------

def test_full_workflow_publish(client, w, db):
    approve_all_rules(db, w.guideline, w.approver)
    r = _submit_review_publish(client, w)
    assert r.status_code == 200, r.text
    v = r.json()["version"]
    assert v["status"] == "published" and v["published_by"] == str(w.approver.id)

    snap = client.get(f"{V(w)}/snapshot").json()
    assert snap["template"]["status"] == "published"
    assert all(rule["status"] == "approved" for rule in snap["rules"].values())
    assert content_hash(snap) == v["content_hash"]

    login(client, w.student)
    [pub] = client.get("/api/v1/templates/published").json()
    assert pub["code"] == "FMIPA-USK-2024-TA-EMPIRIS" and pub["content_hash"] == v["content_hash"]
    assert client.get(f"/api/v1/templates/versions/{w.version.id}").json() == snap


def test_publish_blocked_until_rules_approved(client, w):
    r = _submit_review_publish(client, w)
    assert r.status_code == 422 and r.json()["error"]["code"] == "publish_blocked"
    assert any("extracted" in d for d in r.json()["error"]["details"])


def test_student_cannot_see_drafts(client, w):
    login(client, w.student)
    assert client.get(f"/api/v1/templates/versions/{w.version.id}").status_code == 404
    assert client.get(V(w)).status_code == 403
    assert client.get("/api/v1/templates/published").json() == []


def test_creator_cannot_review_or_publish(client, w, db):
    approve_all_rules(db, w.guideline, w.approver)
    access.grant(db, user_id=w.admin.id, role=AppRole.template_approver,
                 scope=access.Scope(ScopeType.faculty, w.fac.id), granted_by=None)
    db.commit()
    login(client, w.admin)
    client.post(f"{V(w)}/submit")
    r = client.post(f"{V(w)}/reviews", json={"decision": "approve"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "self_review"
    login(client, w.approver)
    client.post(f"{V(w)}/reviews", json={"decision": "approve"})
    login(client, w.admin)
    r = client.post(f"{V(w)}/publish")
    assert r.status_code == 403 and r.json()["error"]["code"] == "self_publish"


def test_publish_requires_approval(client, w, db):
    approve_all_rules(db, w.guideline, w.approver)
    login(client, w.admin)
    client.post(f"{V(w)}/submit")
    login(client, w.approver)
    r = client.post(f"{V(w)}/publish")
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_approved"


def test_request_changes_returns_to_draft(client, w):
    login(client, w.admin)
    client.post(f"{V(w)}/submit")
    login(client, w.approver)
    assert client.post(f"{V(w)}/reviews", json={"decision": "request_changes"}).status_code == 422
    r = client.post(f"{V(w)}/reviews", json={"decision": "request_changes", "notes": "Periksa K5"})
    assert r.status_code == 201
    d = client.get(V(w)).json()
    assert d["version"]["status"] == "draft" and d["approvals"][0]["notes"] == "Periksa K5"


def test_reject_archives(client, w):
    login(client, w.admin)
    client.post(f"{V(w)}/submit")
    login(client, w.approver)
    client.post(f"{V(w)}/reviews", json={"decision": "reject", "notes": "Pedoman diganti"})
    assert client.get(V(w)).json()["version"]["status"] == "archived"


def test_guideline_change_during_review_blocks_publish(client, w, db):
    approve_all_rules(db, w.guideline, w.approver)
    login(client, w.admin)
    client.post(f"{V(w)}/submit")
    gr = rule_by_key(db, "page.margin_left")
    gservice.update_rule(db, gr, w.guideline, gschemas.RulePatch(candidate_value={"amount": 4, "unit": "cm"}),
                         w.admin.id)
    db.commit()
    login(client, w.approver)
    client.post(f"{V(w)}/reviews", json={"decision": "approve"})
    r = client.post(f"{V(w)}/publish")
    assert r.status_code == 422
    assert any("berubah sejak versi diajukan" in d for d in r.json()["error"]["details"])


# --- immutability ---------------------------------------------------------------------------

def _published(client, w, db):
    approve_all_rules(db, w.guideline, w.approver)
    assert _submit_review_publish(client, w).status_code == 200


def test_published_cannot_be_edited_via_api(client, w, db):
    _published(client, w, db)
    login(client, w.admin)
    gid = rule_by_key(db, "page.paper_size").id
    r = client.put(f"{V(w)}/rules/page.paper_size", json={"guideline_rule_id": str(gid)})
    assert r.status_code == 409 and r.json()["error"]["code"] == "version_not_draft"
    assert client.put(f"{V(w)}/structure", json={"structure": []}).status_code == 409
    assert client.delete(V(w)).status_code == 409


def test_new_version_from_published(client, w, db):
    _published(client, w, db)
    login(client, w.admin)
    r = client.post(f"{API}/templates/{w.template.id}/versions", json={"version": "0.4.0"})
    assert r.status_code == 201
    d = r.json()
    assert d["version"]["status"] == "draft" and d["version"]["based_on_version_id"] == str(w.version.id)
    assert len(d["rules"]) == 85
    dup = client.post(f"{API}/templates/{w.template.id}/versions", json={"version": "0.4.0"})
    assert dup.status_code == 409


def test_db_triggers_protect_published(client, w, db, connection):
    _published(client, w, db)
    vid = w.version.id
    for stmt in (
        "UPDATE template_versions SET structure_json = '[]' WHERE id = :v",
        "UPDATE template_versions SET resolved_config_json = '{}' WHERE id = :v",
        "UPDATE template_versions SET status = 'draft' WHERE id = :v",
        "DELETE FROM template_versions WHERE id = :v",
        "UPDATE template_version_rules SET value = '\"A5\"' WHERE template_version_id = :v",
        "DELETE FROM template_version_rules WHERE template_version_id = :v",
        "UPDATE template_approvals SET notes = 'ubah' WHERE template_version_id = :v",
    ):
        sp = connection.begin_nested()
        with pytest.raises(DBAPIError):
            connection.execute(text(stmt), {"v": vid})
        sp.rollback()
    connection.execute(text("UPDATE template_versions SET status = 'archived', archived_at = now() WHERE id = :v"),
                       {"v": vid})


def test_db_trigger_draft_cannot_jump_to_published(w, connection):
    with pytest.raises(DBAPIError, match="in_review"):
        connection.execute(text("UPDATE template_versions SET status = 'published' WHERE id = :v"),
                           {"v": w.version.id})


def test_db_rejects_unsourced_value_on_row(w, connection):
    with pytest.raises(DBAPIError, match="status_needs_source"):
        connection.execute(text("INSERT INTO template_version_rules (id, template_version_id, rule_key, value, status) "
                                "VALUES (gen_random_uuid(), :v, 'page.paper_size', '\"A4\"', 'approved')"),
                           {"v": w.version.id})


# --- impor, dummy, inheritance ---------------------------------------------------------------

def _super_admin_client(client, db):
    sa = make_user(db, "root@example.ac.id", [(AppRole.super_admin, access.GLOBAL)])
    db.commit()
    return login(client, sa), sa


def test_import_rejects_value_differing_from_guideline(client, w):
    snap = load(FMIPA_FILE)
    snap["template"]["version"] = "0.1.1"
    snap["rules"]["page.margin_left"]["value"] = {"amount": 4, "unit": "cm"}
    login(client, w.admin)
    r = client.post(f"{API}/templates/import", json={"scope_type": "faculty", "scope_id": str(w.fac.id),
                                                     "snapshot": snap})
    assert r.status_code == 422 and r.json()["error"]["code"] == "rule_link_failed"
    assert any("page.margin_left" in d for d in r.json()["error"]["details"])


def test_import_rejects_unsourced_value_on_real_template(client, w):
    snap = load(FMIPA_FILE)
    snap["template"]["version"] = "0.1.1"
    snap["rules"]["page.margin_left"]["source"] = None
    login(client, w.admin)
    r = client.post(f"{API}/templates/import", json={"scope_type": "faculty", "scope_id": str(w.fac.id),
                                                     "snapshot": snap})
    assert r.status_code == 422 and "DUMMY" in r.json()["error"]["details"][0]


def test_guideline_from_other_faculty_not_linkable(client, w, db):
    other = db.execute(text("SELECT id FROM faculties WHERE code = 'FT'")).scalar_one()
    access.grant(db, user_id=w.admin.id, role=AppRole.template_admin,
                 scope=access.Scope(ScopeType.faculty, other), granted_by=None)
    db.commit()
    snap = load(FMIPA_FILE)
    snap["template"]["code"] = "FT-TA"
    login(client, w.admin)
    r = client.post(f"{API}/templates/import", json={"scope_type": "faculty", "scope_id": str(other),
                                                     "snapshot": snap})
    assert r.status_code == 422 and any("tidak berlaku" in d for d in r.json()["error"]["details"])


def test_dummy_template_lifecycle(client, w, db):
    c, _ = _super_admin_client(client, db)
    r = c.post(f"{API}/templates/import", json={"scope_type": "global", "snapshot": load(DUMMY_A)})
    assert r.status_code == 201
    d = r.json()
    assert d["version"]["is_dummy"] and {x["status"] for x in d["rules"]} == {"dummy"}
    vid = d["version"]["id"]
    assert c.get(f"{API}/template-versions/{vid}/snapshot").json() == load(DUMMY_A)
    r = c.put(f"{API}/template-versions/{vid}/rules/page.paper_size", json={"value": "A5"})
    assert r.status_code == 422  # di luar katalog registry
    assert c.put(f"{API}/template-versions/{vid}/rules/page.paper_size", json={"value": "letter"}).status_code == 200
    # Bukan production -> boleh diuji terbit; di production diblokir.
    from app.modules.templates import service
    v = db.get(TemplateVersion, vid)
    assert any("DUMMY" in b for b in service.check(db, v, "production").publish_blockers)
    assert not any("DUMMY" in b for b in service.check(db, v, "test").publish_blockers)


def test_unsourced_value_rejected_on_real_template(client, w):
    login(client, w.admin)
    r = client.put(f"{V(w)}/rules/page.paper_size", json={"value": "A4"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "source_required"


def test_link_rule_with_wrong_key(client, w, db):
    login(client, w.admin)
    gid = rule_by_key(db, "page.margin_top").id
    r = client.put(f"{V(w)}/rules/page.margin_left", json={"guideline_rule_id": str(gid)})
    assert r.status_code == 422 and r.json()["error"]["code"] == "rule_key_mismatch"


def test_structure_validated(client, w):
    login(client, w.admin)
    r = client.put(f"{V(w)}/structure", json={"structure": [{"key": "x", "kind": "generated"}]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_structure"


def test_scoped_approver_cannot_review_university_template(client, w, db):
    c, _ = _super_admin_client(client, db)
    snap = copy.deepcopy(load(DUMMY_A))
    snap["template"]["code"] = "USK-BASE"
    vid = c.post(f"{API}/templates/import", json={"scope_type": "university", "scope_id": str(w.uni.id),
                                                  "is_base": True, "snapshot": snap}).json()["version"]["id"]
    assert c.post(f"{API}/template-versions/{vid}/submit").status_code == 200
    login(client, w.approver)  # approver FMIPA tidak berwenang di tingkat universitas
    assert client.post(f"{API}/template-versions/{vid}/reviews", json={"decision": "approve"}).status_code == 403


def test_inheritance_from_published_base(client, w, db):
    """Base FMIPA diterbitkan; template turunan mewarisinya dan override wajib beralasan."""
    approve_all_rules(db, w.guideline, w.approver)
    base_snap = load(FMIPA_FILE)
    base_snap["template"]["code"] = "FMIPA-BASE"
    base_ref = f"FMIPA-BASE@{base_snap['template']['version']}"
    login(client, w.admin)
    r = client.post(f"{API}/templates/import", json={"scope_type": "faculty", "scope_id": str(w.fac.id),
                                                     "is_base": True, "snapshot": base_snap})
    base_vid = r.json()["version"]["id"]
    assert _submit_review_publish(client, w, base_vid).status_code == 200
    # Nilai base berbeda dari anak untuk satu aturan: buat aturan pedoman margin 4 cm (approved).
    login(client, w.admin)
    other = client.post(f"{API}/guidelines/{w.guideline.id}/rules", json={
        "rule_key": "page.margin_left", "candidate_value": {"amount": 4, "unit": "cm"}, "source_page": 50,
        "source_quote": "uji override"}).json()
    login(client, w.approver)
    client.post(f"{API}/guideline-rules/{other['id']}/decision", json={"action": "approve"})

    # Anak: draft FMIPA mewarisi base; hanya simpan satu aturan sendiri yang menimpa base.
    login(client, w.admin)
    r = client.put(f"{V(w)}/extends", json={"parents": [{"parent_version_id": base_vid, "priority": 0}]})
    assert r.status_code == 200 and r.json()["extends"][0]["parent_ref"] == base_ref
    for rule in client.get(V(w)).json()["rules"]:
        if rule["rule_key"] != "page.margin_left":
            assert client.delete(f"{V(w)}/rules/{rule['rule_key']}").status_code == 204
    client.put(f"{V(w)}/rules/page.margin_left", json={"guideline_rule_id": other["id"]})
    assert any("tanpa alasan override" in e for e in client.get(f"{V(w)}/check").json()["render_errors"])

    client.put(f"{V(w)}/rules/page.margin_left",
               json={"guideline_rule_id": other["id"], "override_reason": "Uji: margin kiri prodi 4 cm"})
    snap = client.get(f"{V(w)}/snapshot").json()
    assert snap["rules"]["page.margin_left"]["value"] == {"amount": 4, "unit": "cm"}
    assert snap["rules"]["page.margin_left"]["source"]["inherited_from"] is None
    assert snap["rules"]["page.paper_size"]["source"]["inherited_from"] == base_ref
    assert snap["structure"] == base_snap["structure"] or len(snap["structure"]) == 21
    check = client.get(f"{V(w)}/check").json()
    assert check["render_errors"] == [] and check["publishable"]
    r = _submit_review_publish(client, w)
    assert r.status_code == 200
    trace = db.get(TemplateVersion, w.version.id).resolution_trace_json
    assert trace["parents"] == [base_ref]
    assert trace["rules"]["page.margin_left"]["overrides"] == base_ref


def test_extends_requires_published_base(client, w, db):
    c, _ = _super_admin_client(client, db)
    snap = copy.deepcopy(load(DUMMY_A))
    snap["template"]["code"] = "USK-BASE"
    base_vid = c.post(f"{API}/templates/import", json={"scope_type": "global", "is_base": True,
                                                       "snapshot": snap}).json()["version"]["id"]
    login(client, w.admin)
    r = client.put(f"{V(w)}/extends", json={"parents": [{"parent_version_id": base_vid}]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "parent_not_published"


def test_general_faculty_template_can_be_parent_and_hides_prodi_with_own_template(client, w, db):
    """Template umum fakultas boleh jadi induk (ketentuan khusus prodi); template prodi tidak. Di katalog, prodi yang
    punya template sendiri tidak dicantumkan di bawah template umum untuk jenis dokumen yang sama."""
    from app.modules.org.models import StudyProgram

    approve_all_rules(db, w.guideline, w.approver)
    informatika = db.scalar(select(StudyProgram).where(StudyProgram.faculty_id == w.fac.id,
                                                       StudyProgram.name == "Informatika"))
    login(client, w.admin)
    published = {}
    for code, scope in (("FMIPA-UMUM", {"scope_type": "faculty", "scope_id": str(w.fac.id)}),
                        ("FMIPA-INF", {"scope_type": "study_program", "scope_id": str(informatika.id)})):
        snap = load(FMIPA_FILE)
        snap["template"]["code"] = code
        login(client, w.admin)
        r = client.post(f"{API}/templates/import", json={**scope, "snapshot": snap})
        assert r.status_code == 201, r.text
        published[code] = r.json()["version"]["id"]
        assert _submit_review_publish(client, w, published[code]).status_code == 200

    login(client, w.admin)
    r = client.put(f"{V(w)}/extends", json={"parents": [{"parent_version_id": published["FMIPA-UMUM"]}]})
    assert r.status_code == 200, r.text
    r = client.put(f"{V(w)}/extends", json={"parents": [{"parent_version_id": published["FMIPA-INF"]}]})
    assert r.status_code == 422 and r.json()["error"]["code"] == "not_base_template"

    client.cookies.clear()
    items = client.get("/api/v1/catalog/templates").json()
    umum = next(i for i in items if i["version_id"] == published["FMIPA-UMUM"])
    names = {p["name"] for p in umum["programs"]}
    assert "Informatika" not in names and "Biologi" in names
    inf = next(i for i in items if i["version_id"] == published["FMIPA-INF"])
    assert [p["name"] for p in inf["programs"]] == ["Informatika"]


def test_archive_published(client, w, db):
    _published(client, w, db)
    login(client, w.approver)
    r = client.post(f"{V(w)}/archive")
    assert r.status_code == 200 and r.json()["version"]["status"] == "archived"
    # Snapshot beku tetap tersedia untuk dokumen yang sudah mengunci versi ini.
    assert client.get(f"{V(w)}/snapshot").json()["template"]["status"] == "published"
    login(client, w.student)
    assert client.get("/api/v1/templates/published").json() == []
    assert client.get(f"/api/v1/templates/versions/{w.version.id}").status_code == 200


def test_template_list_scoped(client, w):
    login(client, w.outsider)
    assert client.get(f"{API}/templates").json() == []
    login(client, w.approver2)
    listed = {t["code"]: t for t in client.get(f"{API}/templates").json()}
    assert set(listed) == {"FMIPA-USK-2024-TA-EMPIRIS", "FMIPA-USK-2024-TESIS"}   # Tugas Akhir + Magister
    assert all(t["versions"][0]["status"] == "draft" for t in listed.values())


def test_workflow_audited(client, w, db):
    from app.modules.audit.models import AuditLog
    approve_all_rules(db, w.guideline, w.approver)
    _submit_review_publish(client, w)
    actions = db.scalars(select(AuditLog.action).where(AuditLog.entity_id == w.version.id)
                         .order_by(AuditLog.id)).all()
    assert actions[-3:] == ["template_version.submitted", "template_version.review_approve",
                            "template_version.published"]


def test_public_catalog_lists_published_without_login(client, w, db):
    approve_all_rules(db, w.guideline, w.approver)
    assert _submit_review_publish(client, w).status_code == 200
    client.cookies.clear()
    r = client.get("/api/v1/catalog/templates")
    assert r.status_code == 200
    item = next(i for i in r.json() if i["version_id"] == str(w.version.id))
    assert item["faculty"] and item["university"] and item["document_type"]["name"]
    assert "rules" not in item and "structure" not in item      # isi template tidak dibuka
    assert isinstance(item["programs"], list)
