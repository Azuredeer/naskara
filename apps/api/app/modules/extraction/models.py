import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAt
from app.core.enums import JobStatus, SourceKind, pg_enum
from app.core.ids import uuid7


class GuidelineSource(CreatedAt, Base):
    """Berkas resmi yang menjadi dasar sebuah pedoman (bisa lebih dari satu: panduan + contoh template)."""

    __tablename__ = "guideline_sources"
    __table_args__ = (UniqueConstraint("guideline_id", "position", name="guideline_position"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    guideline_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("guidelines.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)          # source_file_index pada hasil ekstraksi
    kind: Mapped[SourceKind] = mapped_column(pg_enum(SourceKind, "source_kind"))
    file_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stored_files.id", ondelete="RESTRICT"))
    page_count: Mapped[int | None] = mapped_column(Integer)
    scanned_pages: Mapped[int] = mapped_column(Integer, default=0)


class ExtractionRun(Base):
    """Satu ekstraksi otomatis (Claude API) atas berkas-berkas sebuah pedoman."""

    __tablename__ = "extraction_runs"
    __table_args__ = (
        Index("ix_extraction_runs_guideline", "guideline_id", text("requested_at DESC")),
        CheckConstraint("cost_usd IS NULL OR cost_usd >= 0", name="cost_non_negative"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    guideline_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("guidelines.id", ondelete="CASCADE"))
    status: Mapped[JobStatus] = mapped_column(pg_enum(JobStatus, "job_status"), default=JobStatus.queued)
    document_type: Mapped[str] = mapped_column(Text)
    variant: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(Text)
    request_id: Mapped[str | None] = mapped_column(Text)
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)   # jumlah aturan, isu, kutipan terverifikasi
    template_version_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("template_versions.id",
                                                                              ondelete="SET NULL"))
    error_code: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
