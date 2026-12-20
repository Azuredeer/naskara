"""Pengaturan "Masuk/Daftar dengan Google" yang dapat diisi super admin dari aplikasi.

Urutan sumber: nilai yang disimpan admin (tabel app_settings, terenkripsi) → GOOGLE_CLIENT_ID/SECRET di lingkungan
server. Dengan begitu admin cukup menempelkan Client ID & Secret dari Google Cloud Console di halaman Admin →
Pengaturan; tidak perlu mengedit .env atau me-restart server.
"""

import re
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.audit.service import record
from app.modules.settings.models import AppSetting

GOOGLE_KEY = "google_login"
CLIENT_ID_RE = re.compile(r"^[0-9]+-[a-z0-9]+\.apps\.googleusercontent\.com$")


def _stored_google(db: Session) -> dict[str, str] | None:
    row = db.get(AppSetting, GOOGLE_KEY)
    value = row.value if row is not None else None
    if isinstance(value, dict) and value.get("client_id") and value.get("client_secret"):
        return value
    return None


def effective_settings(db: Session, settings: Settings) -> Settings:
    """Settings dengan kredensial Google dari halaman Admin (bila ada) menggantikan nilai lingkungan."""
    stored = _stored_google(db)
    if stored is None:
        return settings
    return settings.model_copy(update={"google_client_id": stored["client_id"],
                                       "google_client_secret": stored["client_secret"]})


def redirect_uri(settings: Settings) -> str:
    return f"{settings.public_base_url.rstrip('/')}/api/v1/auth/google/callback"


def google_status(db: Session, settings: Settings) -> dict[str, Any]:
    row = db.get(AppSetting, GOOGLE_KEY)
    stored = _stored_google(db)
    env = bool(settings.google_client_id and settings.google_client_secret)
    client_id = stored["client_id"] if stored else (settings.google_client_id if env else None)
    secret = stored["client_secret"] if stored else (settings.google_client_secret if env else None)
    return {
        "enabled": bool(stored) or env,
        "source": "admin" if stored else ("server" if env else None),
        "client_id": client_id,
        "secret_hint": f"••••{secret[-4:]}" if secret and len(secret) >= 8 else None,
        "redirect_uri": redirect_uri(settings),
        "javascript_origin": settings.public_base_url.rstrip("/"),
        "updated_at": row.updated_at if stored and row is not None else None,
    }


def set_google(db: Session, actor_id: uuid.UUID, client_id: str, client_secret: str | None, *,
               ip: str | None) -> None:
    client_id = client_id.strip()
    if not CLIENT_ID_RE.match(client_id):
        raise AppError("Client ID tidak dikenali. Salin nilai yang berakhiran .apps.googleusercontent.com "
                       "dari Google Cloud Console.", code="invalid_client_id", status_code=422)
    row = db.get(AppSetting, GOOGLE_KEY)
    previous = row.value if row is not None and isinstance(row.value, dict) else {}
    secret = (client_secret or "").strip() or previous.get("client_secret")
    if not secret:
        raise AppError("Client secret wajib diisi.", code="secret_required", status_code=422)
    if len(secret) < 10 or any(c.isspace() for c in secret):
        raise AppError("Client secret tidak valid. Salin ulang dari Google Cloud Console.",
                       code="invalid_client_secret", status_code=422)
    value = {"client_id": client_id, "client_secret": secret}
    if row is None:
        db.add(AppSetting(key=GOOGLE_KEY, value=value, updated_by=actor_id))
    else:
        row.value, row.updated_by = value, actor_id
    db.flush()
    record(db, action="settings.google_saved", entity_type="app_setting", entity_id=None, actor_id=actor_id, ip=ip,
           client_id=client_id, secret_changed=bool((client_secret or "").strip()))


def clear_google(db: Session, actor_id: uuid.UUID, *, ip: str | None) -> None:
    row = db.get(AppSetting, GOOGLE_KEY)
    if row is not None:
        db.delete(row)
        db.flush()
    record(db, action="settings.google_cleared", entity_type="app_setting", entity_id=None, actor_id=actor_id, ip=ip)
