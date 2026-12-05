from functools import lru_cache
from typing import Annotated, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://usk:usk@localhost:5432/usk_academic_writer"

    allowed_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    allowed_email_domains: Annotated[list[str], NoDecode] = []

    session_cookie_name: str = "usk_session"
    csrf_cookie_name: str = "usk_csrf"
    csrf_header_name: str = "X-CSRF-Token"
    cookie_secure: bool = True
    session_ttl_hours: int = 12

    password_min_length: int = 10

    # Pembatasan laju (dihitung dari audit_logs, tanpa ketergantungan Redis). 0 = nonaktif.
    rate_limit_window_minutes: int = 15
    login_max_failures_per_email: int = 5
    login_max_failures_per_ip: int = 30
    register_max_per_ip_per_hour: int = 10
    feedback_max_per_user_per_hour: int = 20

    # Object storage (ADR: abstraksi; "local" untuk development, "s3" menyusul di M5)
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_dir: str = "var/storage"
    storage_bucket: str = "usk-academic-writer"
    s3_endpoint_url: str | None = None  # mis. http://minio:9000; kosong = AWS S3
    s3_region: str = "us-east-1"
    s3_access_key: str | None = None
    s3_secret_key: str | None = None

    # Antrean render (ADR-008)
    redis_url: str = "redis://localhost:6379/0"
    # celery: lewat worker (produksi/Docker). background: di proses API setelah respons (dev/e2e tanpa Redis).
    # inline: di dalam request (pytest).
    render_mode: Literal["celery", "background", "inline"] = "celery"
    render_step_timeout_s: int = 120
    render_total_timeout_s: int = 300
    render_max_pages: int = 500
    preview_retention_hours: int = 24
    max_asset_bytes: int = 10 * 1024 * 1024
    max_asset_pixels: int = 40_000_000

    # Revisi periodik dokumen saat autosave (ADR-009)
    revision_interval_minutes: int = 10

    @field_validator("allowed_origins", "allowed_email_domains", mode="before")
    @classmethod
    def _split_csv(cls, v: object) -> object:
        if isinstance(v, str):
            return [x.strip().lower() for x in v.split(",") if x.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
