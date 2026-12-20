import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Text, false, text
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAt
from app.core.enums import UserStatus, pg_enum
from app.core.ids import uuid7


class User(CreatedAt, Base):
    __tablename__ = "users"
    __table_args__ = (
        # Email unik tanpa membedakan huruf besar/kecil (pengganti citext; lihat ERD §1.6).
        Index("uq_users_email_lower", text("lower(email)"), unique=True),
        Index("uq_users_external", "external_provider", "external_subject", unique=True,
              postgresql_where="external_provider IS NOT NULL"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    email: Mapped[str] = mapped_column(Text)
    password_hash: Mapped[str | None] = mapped_column(Text)
    display_name: Mapped[str] = mapped_column(Text)
    student_id: Mapped[str | None] = mapped_column(Text)
    study_program_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("study_programs.id", ondelete="SET NULL"))
    status: Mapped[UserStatus] = mapped_column(pg_enum(UserStatus, "user_status"), default=UserStatus.active)
    external_provider: Mapped[str | None] = mapped_column(Text)
    external_subject: Mapped[str | None] = mapped_column(Text)

    @property
    def google_linked(self) -> bool:
        return self.external_provider == "google"

    @property
    def has_password(self) -> bool:
        return bool(self.password_hash)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Setelah reset oleh admin: semua endpoint selain ganti password/me/logout ditolak sampai password diganti.
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())


class UserSession(CreatedAt, Base):
    __tablename__ = "sessions"
    __table_args__ = (Index("ix_sessions_user_id_active", "user_id", postgresql_where="revoked_at IS NULL"),)
    id: Mapped[str] = mapped_column(Text, primary_key=True)  # sha256(token), token mentah hanya di cookie
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    csrf_token_hash: Mapped[str] = mapped_column(Text)
    ip: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PasswordResetToken(CreatedAt, Base):
    """Token reset password sekali pakai. Hanya hash yang disimpan; token mentah hanya ada di email."""

    __tablename__ = "password_reset_tokens"
    __table_args__ = (Index("ix_password_reset_tokens_user", "user_id"),)
    id: Mapped[str] = mapped_column(Text, primary_key=True)  # sha256(token)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    requested_ip: Mapped[str | None] = mapped_column(INET)
