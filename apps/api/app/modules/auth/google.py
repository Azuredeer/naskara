"""Masuk dengan akun Google (OpenID Connect, authorization code flow di server).

Alur: /auth/google/start membuat `state` acak (disimpan di cookie httponly berumur pendek) dan mengarahkan ke
Google. Google kembali ke /auth/google/callback dengan `code`; server menukarnya langsung ke token endpoint
Google lewat TLS, lalu memeriksa id_token (aud, iss, exp, email terverifikasi). Karena id_token diterima
langsung dari Google lewat TLS, pemeriksaan tanda tangan boleh diganti validasi server TLS (OIDC Core 3.1.3.7).

Akun dicari menurut (provider, sub); bila belum ada, akun dengan email terverifikasi yang sama ditautkan;
bila tetap tidak ada, akun mahasiswa baru dibuat tanpa password (masuk hanya lewat Google sampai password diatur
lewat reset password).
"""

import base64
import json
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import AppRole, UserStatus
from app.core.errors import AppError, Forbidden
from app.modules.access import service as access
from app.modules.audit.service import record
from app.modules.auth.models import User
from app.modules.auth.service import find_user_by_email, normalize_email

PROVIDER = "google"
AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 — URL endpoint, bukan rahasia
ISSUERS = {"https://accounts.google.com", "accounts.google.com"}
STATE_COOKIE = "usk_oauth_state"
STATE_TTL_S = 600


def enabled(settings: Settings) -> bool:
    return bool(settings.google_client_id and settings.google_client_secret)


def redirect_uri(settings: Settings) -> str:
    return f"{settings.public_base_url.rstrip('/')}/api/v1/auth/google/callback"


def safe_next(value: str | None) -> str:
    """Hanya jalur relatif di aplikasi ini (cegah open redirect, mis. //evil.com atau https://...)."""
    if not value or not value.startswith("/") or value.startswith("//") or "\\" in value:
        return "/dashboard"
    return value[:500]


@dataclass(frozen=True)
class SavedState:
    state: str
    next_path: str
    link_user_id: str | None = None  # mode "hubungkan": akun yang sedang masuk ditautkan ke akun Google


def new_state(next_path: str | None, link_user_id: str | None = None) -> tuple[str, str]:
    """(state untuk Google, isi cookie). Cookie menyimpan state + tujuan setelah login (+ akun yang ditautkan).

    Cookie tidak perlu ditandatangani: pada mode hubungkan, callback mencocokkan ID ini dengan sesi yang aktif."""
    state = secrets.token_urlsafe(32)
    data = {"s": state, "n": safe_next(next_path)} | ({"l": link_user_id} if link_user_id else {})
    return state, base64.urlsafe_b64encode(json.dumps(data).encode()).decode()


def read_state(cookie: str | None) -> SavedState | None:
    if not cookie:
        return None
    try:
        data = json.loads(base64.urlsafe_b64decode(cookie.encode()).decode())
        return SavedState(str(data["s"]), safe_next(data.get("n")), str(data["l"]) if data.get("l") else None)
    except (ValueError, KeyError, TypeError):
        return None


def authorize_url(settings: Settings, state: str) -> str:
    q = {"client_id": settings.google_client_id, "redirect_uri": redirect_uri(settings), "response_type": "code",
         "scope": "openid email profile", "state": state, "prompt": "select_account"}
    return f"{AUTHORIZE_URL}?{urllib.parse.urlencode(q)}"


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str
    email: str
    name: str


def _decode_jwt_payload(token: str) -> dict:
    try:
        part = token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    except (IndexError, ValueError) as e:
        raise AppError("Respons Google tidak valid.", code="google_invalid_token", status_code=400) from e


def verify_claims(settings: Settings, claims: dict, now: float | None = None) -> GoogleIdentity:
    now = time.time() if now is None else now
    if claims.get("iss") not in ISSUERS or claims.get("aud") != settings.google_client_id:
        raise AppError("Token Google bukan untuk aplikasi ini.", code="google_invalid_token", status_code=400)
    if float(claims.get("exp", 0)) < now - 60:
        raise AppError("Token Google kedaluwarsa. Coba lagi.", code="google_invalid_token", status_code=400)
    if not claims.get("sub") or not claims.get("email"):
        raise AppError("Akun Google tidak memberikan email.", code="google_no_email", status_code=400)
    if claims.get("email_verified") not in (True, "true"):
        raise Forbidden("Email akun Google ini belum terverifikasi.", code="google_email_unverified")
    email = normalize_email(str(claims["email"]))
    return GoogleIdentity(subject=str(claims["sub"]), email=email, name=str(claims.get("name") or email.split("@")[0]))


def exchange_code(settings: Settings, code: str) -> GoogleIdentity:
    body = urllib.parse.urlencode({"code": code, "client_id": settings.google_client_id,
                                   "client_secret": settings.google_client_secret,
                                   "redirect_uri": redirect_uri(settings), "grant_type": "authorization_code"}).encode()
    req = urllib.request.Request(TOKEN_URL, data=body, headers={"Content-Type": "application/x-www-form-urlencoded",
                                                               "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 — URL tetap (https Google)
            data = json.loads(r.read())
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise AppError("Tidak dapat menghubungi Google. Coba lagi.", code="google_unreachable", status_code=502) from e
    if "id_token" not in data:
        raise AppError("Login Google gagal. Coba lagi.", code="google_invalid_token", status_code=400)
    return verify_claims(settings, _decode_jwt_payload(data["id_token"]))


def link_to_user(db: Session, user: User, ident: GoogleIdentity, *, ip: str | None) -> None:
    """Tautkan akun Google ke akun yang sedang masuk (dari halaman Akun)."""
    other = db.scalar(select(User).where(User.external_provider == PROVIDER, User.external_subject == ident.subject))
    if other is not None and other.id != user.id:
        raise Forbidden("Akun Google ini sudah tertaut ke akun Naskara lain.", code="google_in_use")
    if user.external_provider and user.external_provider != PROVIDER:
        raise Forbidden("Akun ini sudah tertaut ke cara masuk lain.", code="external_conflict")
    user.external_provider, user.external_subject = PROVIDER, ident.subject
    record(db, action="auth.google_linked", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip,
           google_email=ident.email)


def unlink(db: Session, user: User, *, ip: str | None) -> None:
    if user.external_provider != PROVIDER:
        raise AppError("Akun ini belum tertaut ke Google.", code="google_not_linked")
    if not user.password_hash:
        raise AppError("Atur password dulu (lewat Lupa password) agar tetap bisa masuk setelah Google dilepas.",
                       code="password_required")
    user.external_provider = user.external_subject = None
    record(db, action="auth.google_unlinked", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip)


def find_or_create_user(db: Session, settings: Settings, ident: GoogleIdentity, *, ip: str | None) -> User:
    user = db.scalar(select(User).where(User.external_provider == PROVIDER, User.external_subject == ident.subject))
    if user is None:
        user = find_user_by_email(db, ident.email)
        if user is not None:
            if user.external_provider and user.external_provider != PROVIDER:
                raise Forbidden("Email ini sudah tertaut ke cara masuk lain.", code="external_conflict")
            user.external_provider, user.external_subject = PROVIDER, ident.subject
            record(db, action="auth.google_linked", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip)
    if user is None:
        domain = ident.email.rsplit("@", 1)[-1]
        if settings.allowed_email_domains and domain not in settings.allowed_email_domains:
            raise Forbidden("Domain email ini tidak diizinkan mendaftar.", code="email_domain_not_allowed")
        user = User(email=ident.email, password_hash=None, display_name=ident.name.strip()[:200],
                    status=UserStatus.active, external_provider=PROVIDER, external_subject=ident.subject)
        db.add(user)
        db.flush()
        access.grant(db, user_id=user.id, role=AppRole.student, scope=access.GLOBAL, granted_by=None)
        record(db, action="user.registered", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip,
               provider=PROVIDER)
    if user.status != UserStatus.active:
        raise Forbidden("Akun tidak aktif. Hubungi admin.", code="account_inactive")
    return user
