import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAt
from app.core.enums import (
    ExtractionMethod,
    GuidelineStatus,
    IssueStatus,
    RuleStatus,
    ScopeType,
    SourceKind,
    pg_enum,
)
from app.core.ids import uuid7


class Guideline(CreatedAt, Base):
    __tablename__ = "guidelines"
    __table_args__ = (CheckConstraint("(scope_type = 'global') = (scope_id IS NULL)", name="scope_consistent"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    scope_type: Mapped[ScopeType] = mapped_column(pg_enum(ScopeType, "scope_type"))
    scope_id: Mapped[uuid.UUID | None]
    code: Mapped[str] = mapped_column(Text, unique=True)
    title: Mapped[str] = mapped_column(Text)
    issuer: Mapped[str | None] = mapped_column(Text)
    document_number: Mapped[str | None] = mapped_column(Text)
    issued_on: Mapped[date | None] = mapped_column(Date)
    effective_from: Mapped[date | None] = mapped_column(Date)
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("guidelines.id", ondelete="RESTRICT"))
    status: Mapped[GuidelineStatus] = mapped_column(pg_enum(GuidelineStatus, "guideline_status"),
                                                    default=GuidelineStatus.draft)
    file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stored_files.id", ondelete="RESTRICT"))
    page_count: Mapped[int | None] = mapped_column(Integer)
    printed_page_offset: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class GuidelineRule(CreatedAt, Base):
    __tablename__ = "guideline_rules"
    __table_args__ = (
        Index("ix_guideline_rules_guideline_id_rule_key", "guideline_id", "rule_key"),
        # C8: status terverifikasi wajib mencatat siapa verifikatornya.
        CheckConstraint("status NOT IN ('verified', 'approved') "
                        "OR (verified_by IS NOT NULL AND verified_at IS NOT NULL)", name="verified_has_verifier"),
        CheckConstraint("status <> 'approved' OR (approved_by IS NOT NULL AND approved_at IS NOT NULL)",
                        name="approved_has_approver"),
        CheckConstraint("status <> 'approved' OR candidate_value IS NOT NULL", name="approved_has_value"),
        CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="confidence_range"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    guideline_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("guidelines.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(Text, unique=True)
    rule_key: Mapped[str] = mapped_column(Text)
    candidate_value: Mapped[Any] = mapped_column(JSONB, nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer)
    source_quote: Mapped[str | None] = mapped_column(Text)
    extraction_method: Mapped[ExtractionMethod] = mapped_column(pg_enum(ExtractionMethod, "extraction_method"))
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    status: Mapped[RuleStatus] = mapped_column(pg_enum(RuleStatus, "rule_status"))
    note: Mapped[str | None] = mapped_column(Text)
    # Berkas sumber kutipan & hasil pemeriksaan kutipan terhadap teks berkas (guidelines/quotes.py).
    source_file_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stored_files.id", ondelete="SET NULL"))
    quote_check: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    verified_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class GuidelineIssue(CreatedAt, Base):
    __tablename__ = "guideline_issues"
    __table_args__ = (UniqueConstraint("guideline_id", "code"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    guideline_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("guidelines.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    pages: Mapped[list[int] | None] = mapped_column(ARRAY(Integer))
    location: Mapped[str | None] = mapped_column(Text)
    proposed_resolution: Mapped[str | None] = mapped_column(Text)
    decision: Mapped[str | None] = mapped_column(Text)
    status: Mapped[IssueStatus] = mapped_column(pg_enum(IssueStatus, "issue_status"), default=IssueStatus.open)
    decided_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class InstitutionAsset(CreatedAt, Base):
    __tablename__ = "institution_assets"
    __table_args__ = (
        CheckConstraint("(scope_type = 'global') = (scope_id IS NULL)", name="scope_consistent"),
        Index("uq_institution_assets_scope_key", "scope_type",
              "scope_id", "asset_key", unique=True, postgresql_nulls_not_distinct=True),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    scope_type: Mapped[ScopeType] = mapped_column(pg_enum(ScopeType, "scope_type"))
    scope_id: Mapped[uuid.UUID | None]
    asset_key: Mapped[str] = mapped_column(Text)
    file_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stored_files.id", ondelete="RESTRICT"))


class GuidelineSource(CreatedAt, Base):
    """Berkas resmi yang menjadi dasar sebuah pedoman (bisa lebih dari satu: panduan PDF + template Word, dsb.)."""

    __tablename__ = "guideline_sources"
    __table_args__ = (UniqueConstraint("guideline_id", "position", name="guideline_position"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    guideline_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("guidelines.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    kind: Mapped[SourceKind] = mapped_column(pg_enum(SourceKind, "source_kind"))
    file_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stored_files.id", ondelete="RESTRICT"))
    page_count: Mapped[int | None] = mapped_column(Integer)
    scanned_pages: Mapped[int] = mapped_column(Integer, default=0)
