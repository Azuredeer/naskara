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

    # URL publik aplikasi web (untuk tautan di email, mis. reset password)
    public_base_url: str = "http://localhost:3000"

    # Email. console: ditulis ke log (development); smtp: kirim lewat SMTP; disabled: reset password via
    # email dimatikan (hanya reset oleh admin).
    mail_backend: Literal["console", "file", "smtp", "disabled"] = "console"
    mail_file_dir: str = "var/mail"  # backend "file": tiap email ditulis sebagai .eml (development/e2e)
    mail_from: str = "Naskara <no-reply@localhost>"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_security: Literal["starttls", "ssl", "none"] = "starttls"
    smtp_timeout_s: int = 15
    password_reset_ttl_minutes: int = 30
    password_reset_max_per_email_per_hour: int = 3
    password_reset_max_per_ip_per_hour: int = 20

    # Masuk dengan Google (OAuth/OpenID Connect). Kosong = tombol Google tidak ditampilkan.
    # Redirect URI yang didaftarkan di Google Cloud Console: {PUBLIC_BASE_URL}/api/v1/auth/google/callback
    google_client_id: str | None = None
    google_client_secret: str | None = None

    # Pencarian DOI (Crossref). Kosongkan CROSSREF_ENABLED=false bila server tidak boleh mengakses internet.
    crossref_enabled: bool = True
    crossref_mailto: str | None = None   # opsional, kontak operator untuk "polite pool" Crossref
    crossref_timeout_s: int = 8
    doi_lookup_max_per_user_per_hour: int = 60

    # Pembersihan berkala (Celery beat / `python -m app.cli cleanup`)
    session_retention_days: int = 30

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
    render_memory_mb: int = 1024   # batas memori per proses LaTeX/biber (Linux); worker 2 job × 1 GB = 2 GB
    preview_retention_hours: int = 24
    max_asset_bytes: int = 10 * 1024 * 1024
    max_asset_pixels: int = 40_000_000

    # Revisi periodik dokumen saat autosave (ADR-009)
    revision_interval_minutes: int = 10

    # Keamanan dokumen (app/core/crypto.py, app/modules/ledger). Buat nilainya: python -m app.cli generate-keys
    # Beberapa kunci enkripsi dipisah koma: yang pertama dipakai menulis, sisanya hanya membaca (rotasi).
    document_encryption_keys: Annotated[list[str], NoDecode] = []
    ledger_signing_key: str | None = None
    # Cap waktu akar buku besar ke blockchain Bitcoin lewat kalender OpenTimestamps (gratis, tanpa dompet).
    # Dijalankan proses API (worker render tidak punya akses internet). Gagal/offline = dicoba lagi nanti.
    opentimestamps_enabled: bool = True
    opentimestamps_calendars: Annotated[list[str], NoDecode] = [
        "https://a.pool.opentimestamps.org",
        "https://b.pool.opentimestamps.org",
        "https://a.pool.eternitywall.com",
    ]
    anchor_interval_minutes: int = 60

    @field_validator("document_encryption_keys", "opentimestamps_calendars", mode="before")
    @classmethod
    def _split_csv_keep_case(cls, v: object) -> object:
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return v

    @field_validator("allowed_origins", "allowed_email_domains", mode="before")
    @classmethod
    def _split_csv(cls, v: object) -> object:
        if isinstance(v, str):
            return [x.strip().lower() for x in v.split(",") if x.strip()]
        return v


    def production_problems(self) -> list[str]:
        """Konfigurasi yang tidak aman/tidak lengkap untuk produksi. API menolak start bila ada."""
        p: list[str] = []
        if not self.cookie_secure:
            p.append("COOKIE_SECURE harus true (cookie sesi hanya lewat HTTPS)")
        if any("localhost" in o or "127.0.0.1" in o for o in self.allowed_origins):
            p.append("ALLOWED_ORIGINS masih berisi localhost")
        if not self.public_base_url.startswith("https://"):
            p.append("PUBLIC_BASE_URL harus https://")
        if "usk:usk@" in self.database_url:
            p.append("DATABASE_URL masih memakai password bawaan development")
        if self.storage_backend == "local":
            p.append("STORAGE_BACKEND=local tidak didukung di produksi (pakai s3)")
        if self.storage_backend == "s3" and (not self.s3_access_key or not self.s3_secret_key):
            p.append("S3_ACCESS_KEY/S3_SECRET_KEY wajib diisi")
        if self.mail_backend in ("console", "file"):
            p.append(f"MAIL_BACKEND={self.mail_backend} tidak mengirim email (tautan reset tersimpan lokal); "
                     "pakai smtp atau disabled")
        if self.mail_backend == "smtp" and not self.smtp_host:
            p.append("SMTP_HOST wajib diisi bila MAIL_BACKEND=smtp")
        if not self.document_encryption_keys:
            p.append("DOCUMENT_ENCRYPTION_KEYS wajib diisi (isi dokumen dienkripsi; buat dengan generate-keys)")
        if not self.ledger_signing_key:
            p.append("LEDGER_SIGNING_KEY wajib diisi (tanda tangan buku besar; buat dengan generate-keys)")
        if self.render_mode == "inline":
            p.append("RENDER_MODE=inline hanya untuk test")
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
