import hmac
import urllib.parse

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core import mailer
from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.deps import Principal, client_ip, current_principal
from app.core.errors import AppError
from app.modules.access.service import active_roles
from app.modules.auth import google, service
from app.modules.settings import service as app_settings
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    AuthOptionsOut,
    ChangePasswordIn,
    LoginIn,
    MeOut,
    PasswordResetConfirmIn,
    PasswordResetRequestIn,
    ProfileIn,
    RegisterIn,
    RoleOut,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _me(db: Session, user: User) -> MeOut:
    return MeOut(user=UserOut.model_validate(user),
                 roles=[RoleOut.model_validate(r) for r in active_roles(db, user.id)])


def _set_cookies(response: Response, settings: Settings, issued: service.IssuedSession) -> None:
    max_age = settings.session_ttl_hours * 3600
    common = {"max_age": max_age, "secure": settings.cookie_secure, "samesite": "lax", "path": "/"}
    response.set_cookie(settings.session_cookie_name, issued.token, httponly=True, **common)
    # Cookie CSRF sengaja dapat dibaca JavaScript (double submit): frontend mengirimnya di header.
    response.set_cookie(settings.csrf_cookie_name, issued.csrf_token, httponly=False, **common)


def _clear_cookies(response: Response, settings: Settings) -> None:
    for name in (settings.session_cookie_name, settings.csrf_cookie_name):
        response.delete_cookie(name, path="/", secure=settings.cookie_secure, samesite="lax")


@router.post("/register", response_model=MeOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, request: Request, response: Response, db: Session = DbSession,
             settings: Settings = Depends(get_settings)) -> MeOut:
    ip = client_ip(request)
    user = service.register(db, settings, email=body.email, password=body.password,
                            display_name=body.display_name, student_id=body.student_id, ip=ip,
                            study_program_id=body.study_program_id)
    issued = service.issue_session(db, settings, user, ip=ip, user_agent=request.headers.get("user-agent"))
    _set_cookies(response, settings, issued)
    return _me(db, user)


@router.post("/login", response_model=MeOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = DbSession,
          settings: Settings = Depends(get_settings)) -> MeOut:
    ip = client_ip(request)
    user = service.authenticate(db, settings, email=body.email, password=body.password, ip=ip)
    issued = service.issue_session(db, settings, user, ip=ip, user_agent=request.headers.get("user-agent"))
    _set_cookies(response, settings, issued)
    return _me(db, user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, p: Principal = Depends(current_principal),
           db: Session = DbSession, settings: Settings = Depends(get_settings)) -> Response:
    service.revoke_session(db, p.session, ip=client_ip(request))
    response.status_code = status.HTTP_204_NO_CONTENT
    _clear_cookies(response, settings)
    return response


@router.get("/me", response_model=MeOut)
def me(p: Principal = Depends(current_principal), db: Session = DbSession) -> MeOut:
    return _me(db, p.user)


@router.put("/me/profile", response_model=MeOut)
def update_profile(body: ProfileIn, request: Request, p: Principal = Depends(current_principal),
                   db: Session = DbSession) -> MeOut:
    service.update_profile(db, p.user, display_name=body.display_name, student_id=body.student_id,
                           study_program_id=body.study_program_id, ip=client_ip(request))
    return _me(db, p.user)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: ChangePasswordIn, request: Request, p: Principal = Depends(current_principal),
                    db: Session = DbSession, settings: Settings = Depends(get_settings)) -> Response:
    service.change_password(db, settings, p.user, p.session, current_password=body.current_password,
                            new_password=body.new_password, ip=client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/options", response_model=AuthOptionsOut)
def options(db: Session = DbSession, settings: Settings = Depends(get_settings)) -> AuthOptionsOut:
    """Fitur akun yang aktif (untuk halaman login/daftar)."""
    settings = app_settings.effective_settings(db, settings)
    return AuthOptionsOut(password_reset_email=mailer.email_enabled(settings),
                          password_min_length=settings.password_min_length,
                          google_login=google.enabled(settings))


@router.get("/google/start", include_in_schema=False)
def google_start(request: Request, next: str | None = None, link: bool = False, db: Session = DbSession,
                 settings: Settings = Depends(get_settings)) -> RedirectResponse:
    """Mulai masuk/daftar dengan Google, atau (link=1) hubungkan akun yang sedang masuk ke akun Google."""
    settings = app_settings.effective_settings(db, settings)  # kredensial dari Admin → Pengaturan, bila ada
    if not google.enabled(settings):
        return RedirectResponse("/account?google=unavailable" if link else "/login?error=google_unavailable",
                                status_code=303)
    link_user = None
    if link:
        resolved = service.resolve_session(db, request.cookies.get(settings.session_cookie_name))
        if resolved is None:
            return RedirectResponse("/login?next=/account", status_code=303)
        link_user = str(resolved[1].id)
    state, cookie = google.new_state(next or ("/account" if link else None), link_user)
    resp = RedirectResponse(google.authorize_url(settings, state), status_code=303)
    resp.set_cookie(google.STATE_COOKIE, cookie, max_age=google.STATE_TTL_S, httponly=True,
                    secure=settings.cookie_secure, samesite="lax", path="/api/v1/auth/google")
    return resp


@router.get("/google/callback", include_in_schema=False)
def google_callback(request: Request, code: str | None = None, state: str | None = None, error: str | None = None,
                    db: Session = DbSession, settings: Settings = Depends(get_settings)) -> RedirectResponse:
    """Kembali dari Google: tukar code, temukan/buat akun, terbitkan sesi, lalu ke halaman tujuan."""
    settings = app_settings.effective_settings(db, settings)
    saved = google.read_state(request.cookies.get(google.STATE_COOKIE))

    def fail(reason: str) -> RedirectResponse:
        target = "/account?google=" if saved and saved.link_user_id else "/login?error="
        resp = RedirectResponse(f"{target}{urllib.parse.quote(reason)}", status_code=303)
        resp.delete_cookie(google.STATE_COOKIE, path="/api/v1/auth/google")
        return resp

    if error:
        return fail("google_cancelled")
    state_ok = saved is not None and bool(state) and hmac.compare_digest(saved.state.encode(), (state or "").encode())
    if not google.enabled(settings) or not code or not state_ok or saved is None:
        return fail("google_state")
    ip = client_ip(request)
    if saved.link_user_id:
        # Hubungkan: hanya untuk sesi yang masih aktif milik akun yang memulai alur ini.
        resolved = service.resolve_session(db, request.cookies.get(settings.session_cookie_name))
        if resolved is None or str(resolved[1].id) != saved.link_user_id:
            return fail("google_state")
        try:
            google.link_to_user(db, resolved[1], google.exchange_code(settings, code), ip=ip)
        except AppError as e:
            db.rollback()
            return fail(e.code or "google_failed")
        resp = RedirectResponse(f"{saved.next_path}?google=linked", status_code=303)
        resp.delete_cookie(google.STATE_COOKIE, path="/api/v1/auth/google")
        return resp
    try:
        user = google.find_or_create_user(db, settings, google.exchange_code(settings, code), ip=ip)
    except AppError as e:
        db.rollback()
        return fail(e.code or "google_failed")
    issued = service.issue_session(db, settings, user, ip=ip, user_agent=request.headers.get("user-agent"))
    resp = RedirectResponse(saved.next_path, status_code=303)
    _set_cookies(resp, settings, issued)
    resp.delete_cookie(google.STATE_COOKIE, path="/api/v1/auth/google")
    return resp


@router.post("/google/unlink", status_code=status.HTTP_204_NO_CONTENT)
def google_unlink(request: Request, p: Principal = Depends(current_principal), db: Session = DbSession) -> None:
    google.unlink(db, p.user, ip=client_ip(request))


RESET_ACCEPTED = {"message": "Bila email tersebut terdaftar, tautan reset password telah dikirim. Periksa kotak "
                             "masuk dan folder spam."}


@router.post("/password-reset", status_code=status.HTTP_202_ACCEPTED)
def request_password_reset(body: PasswordResetRequestIn, request: Request, background: BackgroundTasks,
                           db: Session = DbSession, settings: Settings = Depends(get_settings)) -> dict[str, str]:
    if not mailer.email_enabled(settings):
        raise AppError("Reset password lewat email tidak tersedia. Hubungi admin untuk reset password.",
                       code="password_reset_unavailable", status_code=404)
    issued = service.request_password_reset(db, settings, email=body.email, ip=client_ip(request))
    if issued:
        user, token = issued
        # Dikirim setelah commit (DbSession ber-scope function), di luar jalur respons.
        background.add_task(mailer.send, settings, mailer.Mail(
            to=user.email, subject="Reset password Naskara",
            text=service.reset_mail_text(settings, user, token)))
    return RESET_ACCEPTED


@router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_password_reset(body: PasswordResetConfirmIn, request: Request, db: Session = DbSession,
                           settings: Settings = Depends(get_settings)) -> Response:
    service.reset_password(db, settings, token=body.token, new_password=body.new_password, ip=client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
