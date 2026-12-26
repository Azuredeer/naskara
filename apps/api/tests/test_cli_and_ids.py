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
    created = seed_org(db, data)
    assert created[:2] == ["university USK", "faculty FMIPA"]
    # 8 prodi FMIPA (7 S1 + D3 Manajemen Informatika), 4 prodi FKP, 1 prodi FH, dan 4 prodi FT
    assert sorted(x for x in created if x.startswith("study_program")) == sorted(
        f"study_program {c}" for c in ("S1-INF", "S1-FAR", "S1-BIO", "S1-KIM", "S1-FIS", "S1-MAT", "S1-STA", "D3-MI",
                                       "S1-BDP", "S1-IK", "S1-PSP", "S1-THP", "S1-HK", "S1-TS", "S1-TSDA", "S1-TM", "S1-TI", "S1-TKI", "S1-TLI",
                                       "S1-ARS", "S1-PWK", "S1-TE", "S1-TK", "S1-TG", "S1-TP", "S1-TGF", "S1-TPM",
                                       "D3-TS", "D3-TM", "D3-TL", "S1-PDG"))
    assert "faculty FH" in created and "faculty FT" in created and "faculty FKG" in created and "faculty FP" in created
    assert seed_org(db, data) == []
    uni = db.scalar(select(University))
    assert uni.name == "Universitas Syiah Kuala"
    assert db.scalar(select(Faculty)).name == "Fakultas Matematika dan Ilmu Pengetahuan Alam"


def test_db_dependency_commits_before_response():
    """Regresi M7b: dependency `yield` bawaan FastAPI ber-scope "request" (commit SETELAH respons terkirim),
    sehingga request berikutnya bisa belum melihat data (mis. 401 tepat setelah login)."""
    from pathlib import Path

    from app.core.db import DbSession, get_db

    assert DbSession.dependency is get_db and DbSession.scope == "function"
    app_dir = Path(__file__).resolve().parents[1] / "app"
    offenders = [str(p.relative_to(app_dir)) for p in app_dir.rglob("*.py")
                 if "Depends(get_db)" in p.read_text(encoding="utf-8")]
    assert offenders == [], f"pakai DbSession, bukan Depends(get_db): {offenders}"
