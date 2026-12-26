import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAt
from app.core.enums import JobStatus, RenderKind, pg_enum
from app.core.ids import uuid7


class RenderJob(Base):
    __tablename__ = "render_jobs"
    __table_args__ = (
        Index("ix_render_jobs_queue", "status", "requested_at",
              postgresql_where=text("status IN ('queued', 'running')")),
        Index("ix_render_jobs_document", "document_id", text("requested_at DESC")),
        CheckConstraint("cache_key ~ '^[0-9a-f]{64}$'", name="cache_key_hex"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="RESTRICT"))
    revision_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("document_revisions.id", ondelete="RESTRICT"))
    template_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("template_versions.id", ondelete="RESTRICT"))
    kind: Mapped[RenderKind] = mapped_column(pg_enum(RenderKind, "render_kind"))
    status: Mapped[JobStatus] = mapped_column(pg_enum(JobStatus, "job_status"), default=JobStatus.queued)
    cache_key: Mapped[str] = mapped_column(Text)
    engine: Mapped[str] = mapped_column(Text, default="lualatex")
    attempt: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
    error_node_id: Mapped[str | None] = mapped_column(Text)
    worker_id: Mapped[str | None] = mapped_column(Text)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RenderOutput(CreatedAt, Base):
    __tablename__ = "render_outputs"
    __table_args__ = (Index("ix_render_outputs_cache", "cache_key", "expires_at"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    render_job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("render_jobs.id", ondelete="RESTRICT"), unique=True)
    pdf_file_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stored_files.id", ondelete="RESTRICT"))
    log_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stored_files.id", ondelete="RESTRICT"))
    # Teks yang melewati margin: [{"width_pt", "section_id", "node_id", "page_key"}] (kosong = semua dalam batas)
    warnings: Mapped[list | None] = mapped_column(JSONB)
    # Ekspor sebagian: [{"id", "label", "pages": [halaman PDF, ...]}] urut cetak (kosong = tidak tersedia)
    parts: Mapped[list | None] = mapped_column(JSONB)
    cache_key: Mapped[str] = mapped_column(Text)
    page_count: Mapped[int] = mapped_column(Integer)
    renderer_version: Mapped[str] = mapped_column(Text)
    engine: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
