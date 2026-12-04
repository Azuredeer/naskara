import time

from sqlalchemy import select

from app.cli import SEED_FILE, create_superadmin, seed_org
from app.core.enums import AppRole
from app.core.ids import uuid7
from app.modules.access.service import has_role
from app.modules.org.models import Faculty, University
from tests.conftest import PASSWORD


def test_uuid7_version_and_order():
    a = uuid7()
    time.sleep(0.002)
    b = uuid7()
    assert a.version == 7 and a.variant == "specified in RFC 4122"
    assert a < b


def test_create_superadmin_idempotent(db):
    u1 = create_superadmin(db, "Root@example.ac.id", "Root", PASSWORD)
    u2 = create_superadmin(db, "root@example.ac.id", "Root", PASSWORD)
    assert u1.id == u2.id and has_role(db, u1.id, {AppRole.super_admin})


def test_seed_org_idempotent(db):
    import json

    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    assert seed_org(db, data) == ["university USK", "faculty FMIPA"]
    assert seed_org(db, data) == []
    uni = db.scalar(select(University))
    assert uni.name == "Universitas Syiah Kuala"
    assert db.scalar(select(Faculty)).name == "Fakultas Matematika dan Ilmu Pengetahuan Alam"
