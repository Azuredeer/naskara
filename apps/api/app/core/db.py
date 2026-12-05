from collections.abc import Iterator
from datetime import datetime
from functools import lru_cache

from fastapi import Depends
from sqlalchemy import DateTime, MetaData, create_engine, func
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.core.config import get_settings

NAMING = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)


class CreatedAt:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True)


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Satu transaksi per request: commit bila sukses, rollback bila error."""
    db = _session_factory()()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# Dependency sesi DB untuk router. scope="function": commit dijalankan SEBELUM respons dikirim.
# Bawaan FastAPI untuk dependency `yield` adalah scope "request" (kode setelah yield berjalan setelah
# respons terkirim): klien bisa menerima 200 sebelum data tersimpan (race baca-setelah-tulis, mis. 401
# tepat setelah login) atau bahkan saat commit gagal. Ditemukan lewat e2e M7b.
DbSession = Depends(get_db, scope="function")
