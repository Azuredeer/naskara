import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core import ratelimit, security
from app.core.config import Settings
from app.core.enums import AppRole, UserStatus
from app.core.errors import AppError, Conflict, Forbidden, Unauthenticated
from app.modules.access import service as access
from app.modules.audit.service import record
from app.modules.auth.models import PasswordResetToken, User, UserSession
from app.modules.org.models import StudyProgram


@dataclass
class IssuedSession:
    session: UserSession
    token: str       # hanya dikirim ke cookie, tidak disimpan
    csrf_token: str


def normalize_email(email: str) -> str:
    return email.strip().lower()


def check_password_policy(password: str, settings: Settings, *, email: str | None = None) -> None:
    problems = []
    if len(password) < settings.password_min_length:
        problems.append(f"minimal {settings.password_min_length} karakter")
    if email and password.lower() == email.lower():
        problems.append("tidak boleh sama dengan email")
    if problems:
        raise AppError("Password tidak memenuhi syarat: " + "; ".join(problems) + ".",
                       code="weak_password", details=problems, status_code=422)


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.email) == normalize_email(email)))


def _check_program(db: Session, program_id: uuid.UUID | None) -> None:
    if program_id is not None and db.get(StudyProgram, program_id) is None:
        raise AppError("Program studi tidak ditemukan.", code="study_program_not_found", status_code=422)


def register(db: Session, settings: Settings, *, email: str, password: str, display_name: str,
             student_id: str | None, ip: str | None, study_program_id: uuid.UUID | None = None) -> User:
    email = normalize_email(email)
    domain = email.rsplit("@", 1)[-1]
    if settings.allowed_email_domains and domain not in settings.allowed_email_domains:
        raise Forbidden("Domain email ini tidak diizinkan mendaftar.", code="email_domain_not_allowed")
    ratelimit.check_register(db, ip=ip, per_hour=settings.register_max_per_ip_per_hour)
    check_password_policy(password, settings, email=email)
    if find_user_by_email(db, email):
        raise Conflict("Email sudah terdaftar.", code="email_taken")
    _check_program(db, study_program_id)
    user = User(email=email, password_hash=security.hash_password(password), display_name=display_name.strip(),
                student_id=(student_id or "").strip() or None, status=UserStatus.active,
                study_program_id=study_program_id)
    db.add(user)
    db.flush()
    # Mahasiswa mandiri mendapat peran student global; scope prodi menyusul setelah prodi dipilih.
    access.grant(db, user_id=user.id, role=AppRole.student, scope=access.GLOBAL, granted_by=None)
    record(db, action="user.registered", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip)
    return user


def authenticate(db: Session, settings: Settings, *, email: str, password: str, ip: str | None) -> User:
    # Diperiksa sebelum verifikasi password: saat terkunci, password benar pun ditolak (anti tebak).
    ratelimit.check_login(db, email=normalize_email(email), ip=ip, window_minutes=settings.rate_limit_window_minutes,
                          per_email=settings.login_max_failures_per_email, per_ip=settings.login_max_failures_per_ip)
    user = find_user_by_email(db, email)
    if not security.verify_password(user.password_hash if user else None, password) or user is None:
        record(db, action="auth.login_failed", entity_type="user", entity_id=user.id if user else None,
               ip=ip, email=normalize_email(email))
        db.commit()  # jejak percobaan gagal tetap tersimpan walau request berakhir error
        raise Unauthenticated("Email atau password salah.", code="invalid_credentials")
    if user.status != UserStatus.active:
        raise Forbidden("Akun tidak aktif. Hubungi admin.", code="account_inactive")
    if security.needs_rehash(user.password_hash or ""):
        user.password_hash = security.hash_password(password)
    return user


def issue_session(db: Session, settings: Settings, user: User, *, ip: str | None,
                  user_agent: str | None) -> IssuedSession:
    token, csrf = security.new_token(), security.new_token()
    now = datetime.now(UTC)
    s = UserSession(id=security.token_hash(token), user_id=user.id, csrf_token_hash=security.token_hash(csrf),
                    ip=ip, user_agent=(user_agent or "")[:500] or None,
                    expires_at=now + timedelta(hours=settings.session_ttl_hours))
    db.add(s)
    user.last_login_at = now
    record(db, action="auth.login", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip)
    return IssuedSession(s, token, csrf)


def resolve_session(db: Session, token: str | None) -> tuple[UserSession, User] | None:
    if not token:
        return None
    s = db.get(UserSession, security.token_hash(token))
    if s is None or s.revoked_at is not None or s.expires_at <= datetime.now(UTC):
        return None
    user = db.get(User, s.user_id)
    if user is None or user.status != UserStatus.active:
        return None
    return s, user


def revoke_session(db: Session, s: UserSession, *, ip: str | None) -> None:
    s.revoked_at = datetime.now(UTC)
    record(db, action="auth.logout", entity_type="user", entity_id=s.user_id, actor_id=s.user_id, ip=ip)


def revoke_all_sessions(db: Session, user: User, *, except_id: str | None = None) -> None:
    stmt = update(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
    if except_id:
        stmt = stmt.where(UserSession.id != except_id)
    db.execute(stmt.values(revoked_at=datetime.now(UTC)))


def change_password(db: Session, settings: Settings, user: User, current: UserSession, *,
                    current_password: str, new_password: str, ip: str | None) -> None:
    if not security.verify_password(user.password_hash, current_password):
        raise AppError("Password saat ini salah.", code="invalid_credentials", status_code=400)
    check_password_policy(new_password, settings, email=user.email)
    if security.verify_password(user.password_hash, new_password):
        raise AppError("Password baru harus berbeda dari password saat ini.", code="password_reused", status_code=400)
    user.password_hash = security.hash_password(new_password)
    user.must_change_password = False
    revoke_all_sessions(db, user, except_id=current.id)
    record(db, action="auth.password_changed", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip)


def update_profile(db: Session, user: User, *, display_name: str, student_id: str | None,
                   study_program_id: uuid.UUID | None, ip: str | None) -> User:
    """Data diri & kampus. Dokumen lama tetap tercatat di prodi saat dibuat (tidak dipindahkan)."""
    _check_program(db, study_program_id)
    changed = {k: v for k, v in {"display_name": display_name.strip(), "student_id": (student_id or "").strip() or None,
                                 "study_program_id": study_program_id}.items() if getattr(user, k) != v}
    for k, v in changed.items():
        setattr(user, k, v)
    if changed:
        record(db, action="user.profile_updated", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip,
               fields=sorted(changed))
    return user


# --- reset password ------------------------------------------------------------------------------

def request_password_reset(db: Session, settings: Settings, *, email: str, ip: str | None) -> tuple[User, str] | None:
    """Buat token reset bila akun ada dan aktif. Respons API selalu sama (tanpa enumerasi akun).

    Mengembalikan (user, token mentah) untuk dikirim lewat email setelah commit, atau None.
    """
    email = normalize_email(email)
    ratelimit.check_password_reset(db, email=email, ip=ip, per_email=settings.password_reset_max_per_email_per_hour,
                                   per_ip=settings.password_reset_max_per_ip_per_hour)
    user = find_user_by_email(db, email)
    record(db, action="auth.password_reset_requested", entity_type="user", entity_id=user.id if user else None,
           ip=ip, email=email)
    if user is None or user.status != UserStatus.active:
        return None
    now = datetime.now(UTC)
    # Hanya token terbaru yang berlaku.
    db.execute(update(PasswordResetToken)
               .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
               .values(used_at=now))
    token = security.new_token()
    db.add(PasswordResetToken(id=security.token_hash(token), user_id=user.id, requested_ip=ip,
                              expires_at=now + timedelta(minutes=settings.password_reset_ttl_minutes)))
    return user, token


def reset_password(db: Session, settings: Settings, *, token: str, new_password: str, ip: str | None) -> User:
    now = datetime.now(UTC)
    t = db.get(PasswordResetToken, security.token_hash(token), with_for_update=True)
    user = db.get(User, t.user_id) if t else None
    if t is None or t.used_at is not None or t.expires_at <= now or user is None or user.status != UserStatus.active:
        raise AppError("Tautan reset tidak berlaku atau sudah kedaluwarsa. Minta tautan baru.",
                       code="reset_token_invalid", status_code=400)
    check_password_policy(new_password, settings, email=user.email)
    t.used_at = now
    user.password_hash = security.hash_password(new_password)
    user.must_change_password = False
    revoke_all_sessions(db, user)
    record(db, action="auth.password_reset", entity_type="user", entity_id=user.id, actor_id=user.id, ip=ip)
    return user


def admin_reset_password(db: Session, admin: User, user: User, *, ip: str | None) -> str:
    """Password sementara dari super admin; pengguna wajib menggantinya saat login berikutnya."""
    if admin.id == user.id:
        raise AppError("Gunakan Ganti password untuk akun Anda sendiri.", code="self_reset", status_code=400)
    temporary = security.temporary_password()
    user.password_hash = security.hash_password(temporary)
    user.must_change_password = True
    revoke_all_sessions(db, user)
    db.execute(update(PasswordResetToken)
               .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
               .values(used_at=datetime.now(UTC)))
    record(db, action="auth.password_reset_by_admin", entity_type="user", entity_id=user.id, actor_id=admin.id, ip=ip)
    return temporary


def reset_mail_text(settings: Settings, user: User, token: str) -> str:
    # Token di fragmen URL (#): tidak terkirim ke server web maupun tercatat di log akses/Referer.
    link = f"{settings.public_base_url.rstrip('/')}/reset-password#token={token}"
    return (
        f"Halo {user.display_name},\n\n"
        "Kami menerima permintaan untuk mengatur ulang password akun USK Academic Writer Anda.\n"
        f"Buka tautan berikut dalam {settings.password_reset_ttl_minutes} menit:\n\n{link}\n\n"
        "Tautan hanya dapat dipakai sekali. Bila Anda tidak meminta reset, abaikan email ini; password Anda "
        "tidak berubah.\n"
    )
