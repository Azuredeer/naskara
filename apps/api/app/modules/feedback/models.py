import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.enums import FeedbackCategory, FeedbackStatus, pg_enum
from app.core.ids import uuid7


class Feedback(Base):
    """Umpan balik pengguna dari dalam aplikasi (pilot). Isi pesan adalah data pengguna: hanya admin yang membaca."""

    __tablename__ = "feedback"
    __table_args__ = (
        Index("ix_feedback_status", "status", text("created_at DESC")),
        CheckConstraint("char_length(message) BETWEEN 1 AND 4000", name="message_length"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("documents.id", ondelete="SET NULL"))
    category: Mapped[FeedbackCategory] = mapped_column(pg_enum(FeedbackCategory, "feedback_category"))
    message: Mapped[str] = mapped_column(Text)
    page_path: Mapped[str | None] = mapped_column(Text)
    context: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)  # mis. user agent, job render terakhir
    status: Mapped[FeedbackStatus] = mapped_column(pg_enum(FeedbackStatus, "feedback_status"),
                                                   default=FeedbackStatus.new)
    admin_note: Mapped[str | None] = mapped_column(Text)
    handled_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())
