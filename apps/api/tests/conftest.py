"""Test memakai PostgreSQL sungguhan (trigger & constraint ikut diuji).

Set TEST_DATABASE_URL ke database KHUSUS test: skemanya dihapus dan dibuat ulang di awal sesi.
Setiap test berjalan di dalam satu transaksi yang di-rollback di akhir, sehingga commit di aplikasi
menjadi SAVEPOINT dan tidak ada data yang tertinggal.
"""

import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.main import create_app

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://usk:usk@localhost:5432/usk_test")
ORIGIN = "http://localhost:3000"
PASSWORD = "rahasia-panjang-123"


def settings_for_test() -> Settings:
    return Settings(environment="test", database_url=TEST_DATABASE_URL, cookie_secure=False,
                    allowed_origins=[ORIGIN], allowed_email_domains=[])


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    if "test" not in TEST_DATABASE_URL.rsplit("/", 1)[-1]:
        pytest.exit("TEST_DATABASE_URL harus menunjuk database yang namanya mengandung 'test'.")
    eng = create_engine(TEST_DATABASE_URL)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.attributes["database_url"] = TEST_DATABASE_URL
    cfg.attributes["configure_logger"] = False
    command.upgrade(cfg, "head")
    yield eng
    eng.dispose()


@pytest.fixture
def connection(engine: Engine) -> Iterator[Connection]:
    conn = engine.connect()
    outer = conn.begin()
    yield conn
    outer.rollback()
    conn.close()


@pytest.fixture
def db(connection: Connection) -> Iterator[Session]:
    s = Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False)
    yield s
    s.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    app = create_app(background_tasks=False)

    def _db() -> Iterator[Session]:
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_settings] = settings_for_test
    with TestClient(app, headers={"Origin": ORIGIN}) as c:
        yield c


def csrf_headers(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("usk_csrf", "")}


def register(client: TestClient, email: str = "mhs@example.ac.id", **kw) -> dict:
    body = {"email": email, "password": PASSWORD, "display_name": "Mahasiswa Uji", **kw}
    r = client.post("/api/v1/auth/register", json=body)
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def admin_client(client: TestClient, db: Session) -> TestClient:
    from app.cli import create_superadmin

    create_superadmin(db, "admin@example.ac.id", "Admin Uji", PASSWORD)
    db.commit()
    r = client.post("/api/v1/auth/login", json={"email": "admin@example.ac.id", "password": PASSWORD})
    assert r.status_code == 200, r.text
    client.headers.update(csrf_headers(client))
    return client
