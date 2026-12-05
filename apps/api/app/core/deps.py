"""Dependency FastAPI: sesi, CSRF, dan otorisasi."""

import ipaddress
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.enums import AppRole
from app.core.errors import Forbidden, Unauthenticated
from app.modules.access import service as access
from app.modules.auth import service as auth
from app.modules.auth.models import User, UserSession

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
# Setelah reset oleh admin, hanya ini yang boleh sampai password diganti.
PASSWORD_CHANGE_ALLOWED = {"/api/v1/auth/me", "/api/v1/auth/change-password", "/api/v1/auth/logout"}


@dataclass
class Principal:
    user: User
    session: UserSession


def client_ip(request: Request) -> str | None:
    """IP klien untuk audit. Di belakang reverse proxy, uvicorn --proxy-headers mengisi request.client."""
    host = request.client.host if request.client else None
    try:
        return str(ipaddress.ip_address(host)) if host else None
    except ValueError:
        return None


def check_origin(request: Request, settings: Settings = Depends(get_settings)) -> None:
    """Lapis tambahan di atas SameSite=Lax: tolak request pengubah data dari origin asing."""
    origin = request.headers.get("origin")
    if request.method in UNSAFE_METHODS and origin and origin.lower() not in settings.allowed_origins:
        raise Forbidden("Origin tidak diizinkan.", code="origin_not_allowed")


def current_principal(request: Request, db: Session = DbSession,
                      settings: Settings = Depends(get_settings)) -> Principal:
    resolved = auth.resolve_session(db, request.cookies.get(settings.session_cookie_name))
    if resolved is None:
        raise Unauthenticated("Silakan login terlebih dahulu.")
    s, user = resolved
    if user.must_change_password and request.url.path not in PASSWORD_CHANGE_ALLOWED:
        raise Forbidden("Ganti password sementara Anda terlebih dahulu.", code="password_change_required")
    if request.method in UNSAFE_METHODS:
        sent = request.headers.get(settings.csrf_header_name, "")
        if not sent or not security.same_token(sent, s.csrf_token_hash):
            raise Forbidden("Token CSRF tidak valid.", code="csrf_failed")
    return Principal(user, s)


def require_role(*roles: AppRole) -> Callable[..., Principal]:
    """Peran global (atau super_admin). Pemeriksaan berscope dilakukan di service masing-masing modul."""

    def dep(p: Principal = Depends(current_principal), db: Session = DbSession) -> Principal:
        if not access.has_role(db, p.user.id, set(roles)):
            raise Forbidden("Anda tidak memiliki akses untuk tindakan ini.")
        return p

    return dep
