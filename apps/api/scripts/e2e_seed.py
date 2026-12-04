"""Siapkan database untuk test end-to-end web (Playwright).

HANYA untuk database yang namanya mengandung 'e2e': skema dihapus dan dibuat ulang.
  DATABASE_URL=postgresql+psycopg://.../usk_e2e python scripts/e2e_seed.py
Pengguna (password sama, E2E_PASSWORD atau default di bawah):
  root@e2e.example.ac.id (super_admin), admin@e2e.example.ac.id (template_admin FMIPA),
  approver@e2e.example.ac.id (template_approver FMIPA), mhs@e2e.example.ac.id (student)
"""

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.models  # noqa: E402,F401
from app.cli import SEED_FILE, create_superadmin, seed_org  # noqa: E402
from app.core import security  # noqa: E402
from app.core.enums import AppRole, ScopeType  # noqa: E402
from app.modules.access import service as access  # noqa: E402
from app.modules.auth.models import User  # noqa: E402
from app.modules.org.models import Faculty  # noqa: E402
from app.seed_fmipa import seed_fmipa  # noqa: E402

PASSWORD = os.environ.get("E2E_PASSWORD", "e2e-rahasia-123")


def main() -> None:
    import json

    url = os.environ["DATABASE_URL"]
    if "e2e" not in url.rsplit("/", 1)[-1]:
        sys.exit("Menolak: nama database harus mengandung 'e2e'.")
    engine = create_engine(url)
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.attributes["database_url"] = url
    cfg.attributes["configure_logger"] = False
    command.upgrade(cfg, "head")

    with Session(engine) as db, db.begin():
        seed_org(db, json.loads(SEED_FILE.read_text(encoding="utf-8")))
        seed_fmipa(db)
        fac = db.scalar(select(Faculty).where(Faculty.code == "FMIPA"))
        fs = access.Scope(ScopeType.faculty, fac.id)
        create_superadmin(db, "root@e2e.example.ac.id", "Super Admin", PASSWORD)
        for email, name, role, scope in [
            ("admin@e2e.example.ac.id", "Admin Template", AppRole.template_admin, fs),
            ("approver@e2e.example.ac.id", "Approver Template", AppRole.template_approver, fs),
            ("mhs@e2e.example.ac.id", "Mahasiswa Uji", AppRole.student, access.GLOBAL),
        ]:
            u = User(email=email, display_name=name, password_hash=security.hash_password(PASSWORD))
            db.add(u)
            db.flush()
            access.grant(db, user_id=u.id, role=role, scope=scope, granted_by=None)
    print("e2e: database siap")


if __name__ == "__main__":
    main()
