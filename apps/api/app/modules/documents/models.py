import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAt
from app.core.encrypted import EncryptedJSONB
from app.core.enums import DocumentStatus, ReferenceType, RevisionReason, pg_enum
from app.core.ids import uuid7


class Document(CreatedAt, Base):
    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_owner_updated", "owner_id", text("updated_at DESC"),
              postgresql_where=text("deleted_at IS NULL")),
        Index("ix_documents_template_version_id", "template_version_id"),
        CheckConstraint("head_version >= 1", name="head_version_positive"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    template_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("template_versions.id", ondelete="RESTRICT"))
    study_program_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("study_programs.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(Text)
    status: Mapped[DocumentStatus] = mapped_column(pg_enum(DocumentStatus, "document_status"),
                                                  default=DocumentStatus.active)
    schema_version: Mapped[str] = mapped_column(Text)
    # Terenkripsi AES-256-GCM saat tersimpan (app/core/crypto.py).
    content_json: Mapped[dict[str, Any]] = mapped_column(EncryptedJSONB)
    head_version: Mapped[int] = mapped_column(Integer, default=1)
    last_saved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DocumentRevision(Base):
    """Append-only (C7)."""

    __tablename__ = "document_revisions"
    __table_args__ = (
        UniqueConstraint("document_id", "revision_no"),  # C12
        CheckConstraint("content_sha256 ~ '^[0-9a-f]{64}$'", name="sha256_hex"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="RESTRICT"))
    revision_no: Mapped[int] = mapped_column(Integer)
    head_version: Mapped[int] = mapped_column(Integer)
    content_json: Mapped[dict[str, Any]] = mapped_column(EncryptedJSONB)  # terenkripsi
    # SHA-256 isi polos (kanonik): sidik jari revisi yang dicatat di buku besar (app/modules/ledger).
    content_sha256: Mapped[str] = mapped_column(Text)
    reason: Mapped[RevisionReason] = mapped_column(pg_enum(RevisionReason, "revision_reason"))
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DocumentAsset(CreatedAt, Base):
    __tablename__ = "document_assets"
    __table_args__ = (
        Index("ix_document_assets_document_id", "document_id", postgresql_where=text("deleted_at IS NULL")),
        CheckConstraint("width_px > 0 AND height_px > 0", name="dimensions_positive"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="RESTRICT"))
    file_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stored_files.id", ondelete="RESTRICT"))
    width_px: Mapped[int] = mapped_column(Integer)
    height_px: Mapped[int] = mapped_column(Integer)
    dpi: Mapped[int | None] = mapped_column(Integer)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BibReference(CreatedAt, Base):
    __tablename__ = "bib_references"
    __table_args__ = (
        Index("ix_bib_references_owner", "owner_id", postgresql_where=text("deleted_at IS NULL")),
        Index("uq_bib_references_owner_doi", "owner_id", text("lower(doi)"), unique=True,
              postgresql_where=text("doi IS NOT NULL AND deleted_at IS NULL")),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    type: Mapped[ReferenceType] = mapped_column(pg_enum(ReferenceType, "reference_type"))
    title: Mapped[str] = mapped_column(Text)
    authors: Mapped[list[dict[str, str]]] = mapped_column(JSONB)
    year: Mapped[int] = mapped_column(Integer)
    container_title: Mapped[str | None] = mapped_column(Text)
    publisher: Mapped[str | None] = mapped_column(Text)
    volume: Mapped[str | None] = mapped_column(Text)
    issue: Mapped[str | None] = mapped_column(Text)
    pages: Mapped[str | None] = mapped_column(Text)
    doi: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(Text)
    accessed_on: Mapped[date | None] = mapped_column(Date)
    extra: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DocumentCitation(Base):
    __tablename__ = "document_citations"
    __table_args__ = (Index("ix_document_citations_reference_id", "reference_id"),)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True)
    node_id: Mapped[str] = mapped_column(Text, primary_key=True)
    reference_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("bib_references.id", ondelete="RESTRICT"),
                                                    primary_key=True)
    locator: Mapped[str | None] = mapped_column(Text)


class DocumentTemplateMigration(Base):
    __tablename__ = "document_template_migrations"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="RESTRICT"))
    from_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("template_versions.id", ondelete="RESTRICT"))
    to_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("template_versions.id", ondelete="RESTRICT"))
    revision_before_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("document_revisions.id", ondelete="RESTRICT"))
    revision_after_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("document_revisions.id", ondelete="RESTRICT"))
    migrated_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    migrated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
