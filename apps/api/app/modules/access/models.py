import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.enums import AppRole, ScopeType, pg_enum
from app.core.ids import uuid7


class RoleAssignment(Base):
    __tablename__ = "role_assignments"
    __table_args__ = (
        # C10: scope_id kosong tepat ketika scope global.
        CheckConstraint("(scope_type = 'global') = (scope_id IS NULL)", name="scope_consistent"),
        # C13: satu peran aktif unik per (user, role, scope). COALESCE karena NULL tidak dianggap sama.
        Index("uq_role_assignments_active", "user_id", "role", "scope_type",
              text("COALESCE(scope_id, '00000000-0000-0000-0000-000000000000'::uuid)"),
              unique=True, postgresql_where=text("revoked_at IS NULL")),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role: Mapped[AppRole] = mapped_column(pg_enum(AppRole, "app_role"))
    scope_type: Mapped[ScopeType] = mapped_column(pg_enum(ScopeType, "scope_type"))
    scope_id: Mapped[uuid.UUID | None]
    granted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
