"""Helper test M3: data FMIPA, pengguna berperan, dan login bergantian."""

import json
from dataclasses import dataclass

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cli import SEED_FILE as ORG_SEED
from app.cli import seed_org
from app.core import security
from app.core.enums import AppRole, ScopeType
from app.modules.access import service as access
from app.modules.auth.models import User
from app.modules.guidelines.models import Guideline, GuidelineRule
from app.modules.org.models import Faculty, University
from app.modules.templates.models import Template, TemplateVersion
from app.seed_fmipa import REPO_ROOT, seed_fmipa
from tests.conftest import PASSWORD

FMIPA_FILE = REPO_ROOT / "template-library" / "fakultas-matematika-dan-ilmu-pengetahuan-alam" / "laporan-ta-empiris.json"
DUMMY_A = REPO_ROOT / "fixtures" / "dummy" / "template-a.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class World:
    fac: Faculty
    uni: University
    guideline: Guideline
    template: Template
    version: TemplateVersion
    admin: User       # template_admin FMIPA
    approver: User    # template_approver FMIPA
    approver2: User   # template_approver FMIPA (kedua)
    outsider: User    # template_approver di fakultas lain
    student: User


def make_user(db: Session, email: str, roles: list[tuple[AppRole, access.Scope]] = ()) -> User:
    u = User(email=email, display_name=email.split("@")[0], password_hash=security.hash_password(PASSWORD))
    db.add(u)
    db.flush()
    for role, scope in roles:
        access.grant(db, user_id=u.id, role=role, scope=scope, granted_by=None)
    return u


def build_world(db: Session) -> World:
    seed_org(db, load(ORG_SEED))
    seed_fmipa(db)
    uni = db.scalar(select(University).where(University.code == "USK"))
    fac = db.scalar(select(Faculty).where(Faculty.code == "FMIPA"))
    other = Faculty(university_id=uni.id, code="FX", name="Fakultas Lain (uji)")
    db.add(other)
    db.flush()
    fs = access.Scope(ScopeType.faculty, fac.id)
    w = World(
        fac=fac, uni=uni,
        guideline=db.scalar(select(Guideline)),
        template=db.scalar(select(Template)),
        version=db.scalar(select(TemplateVersion)),
        admin=make_user(db, "admin@example.ac.id", [(AppRole.template_admin, fs)]),
        approver=make_user(db, "approver@example.ac.id", [(AppRole.template_approver, fs)]),
        approver2=make_user(db, "approver2@example.ac.id", [(AppRole.template_approver, fs)]),
        outsider=make_user(db, "luar@example.ac.id",
                           [(AppRole.template_approver, access.Scope(ScopeType.faculty, other.id))]),
        student=make_user(db, "mhs@example.ac.id", [(AppRole.student, access.GLOBAL)]),
    )
    # Versi hasil seed dibuat CLI (created_by kosong); anggap dibuat admin agar aturan 4-mata teruji.
    w.version.created_by = w.admin.id
    db.commit()
    return w


def login(client: TestClient, user: User) -> TestClient:
    client.cookies.clear()
    r = client.post("/api/v1/auth/login", json={"email": user.email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    client.headers["X-CSRF-Token"] = client.cookies.get("usk_csrf")
    return client


def approve_all_rules(db: Session, guideline: Guideline, approver: User) -> None:
    from app.modules.guidelines import schemas, service

    for r in db.scalars(select(GuidelineRule).where(GuidelineRule.guideline_id == guideline.id)):
        service.decide_rule(db, r, guideline, schemas.RuleDecisionIn(action="approve"), approver.id)
    db.commit()


def rule_by_key(db: Session, key: str) -> GuidelineRule:
    return db.scalar(select(GuidelineRule).where(GuidelineRule.rule_key == key))
