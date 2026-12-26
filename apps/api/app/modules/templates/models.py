import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAt
from app.core.enums import ApprovalDecision, RuleStatus, ScopeType, TemplateStatus, VersionStatus, pg_enum
from app.core.ids import uuid7


class Template(CreatedAt, Base):
    __tablename__ = "templates"
    __table_args__ = (
        CheckConstraint("(scope_type = 'global') = (scope_id IS NULL)", name="scope_consistent"),
        Index("ix_templates_scope", "scope_type", "scope_id", "document_type_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    code: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    scope_type: Mapped[ScopeType] = mapped_column(pg_enum(ScopeType, "scope_type"))
    scope_id: Mapped[uuid.UUID | None]
    document_type_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("document_types.id", ondelete="RESTRICT"))
    variant: Mapped[str | None] = mapped_column(Text)
    is_base: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[TemplateStatus] = mapped_column(pg_enum(TemplateStatus, "template_status"),
                                                  default=TemplateStatus.active)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class TemplateVersion(CreatedAt, Base):
    __tablename__ = "template_versions"
    __table_args__ = (
        UniqueConstraint("template_id", "version"),
        Index("ix_template_versions_template_id_status", "template_id", "status"),
        CheckConstraint("version ~ '^[0-9]+\\.[0-9]+\\.[0-9]+$'", name="semver"),
        # C3 (bagian DB): versi yang pernah terbit wajib punya snapshot beku.
        CheckConstraint("published_at IS NULL OR (resolved_config_json IS NOT NULL AND content_hash IS NOT NULL)",
                        name="published_frozen"),
        CheckConstraint("status <> 'published' OR (resolved_config_json IS NOT NULL AND published_at IS NOT NULL "
                        "AND published_by IS NOT NULL)", name="published_complete"),
        # C9: pembuat versi tidak boleh menerbitkannya sendiri.
        CheckConstraint("published_by IS NULL OR created_by IS NULL OR published_by <> created_by",
                        name="publisher_not_creator"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    template_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("templates.id", ondelete="RESTRICT"))
    version: Mapped[str] = mapped_column(Text)
    status: Mapped[VersionStatus] = mapped_column(pg_enum(VersionStatus, "version_status"),
                                                 default=VersionStatus.draft)
    schema_version: Mapped[str] = mapped_column(Text)
    registry_version: Mapped[str] = mapped_column(Text)
    layout_pack_name: Mapped[str] = mapped_column(Text)
    layout_pack_version: Mapped[str] = mapped_column(Text)
    structure_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    # Pilihan format dokumen (template.schema.json `options`); aturannya merujuk aturan pedoman seperti rule biasa.
    format_options_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    resolved_config_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    resolution_trace_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    content_hash: Mapped[str | None] = mapped_column(Text)
    is_dummy: Mapped[bool] = mapped_column(Boolean, default=False)
    based_on_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("template_versions.id", ondelete="RESTRICT"))
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TemplateVersionRule(Base):
    __tablename__ = "template_version_rules"
    __table_args__ = (
        UniqueConstraint("template_version_id", "rule_key"),  # C11
        Index("ix_template_version_rules_guideline_rule_id", "guideline_rule_id"),
        # Nilai non-null pada template non-dummy wajib bersumber dari aturan pedoman (dicek service;
        # di sini: status approved/verified/extracted hanya untuk baris yang tertaut pedoman).
        CheckConstraint("status IN ('unknown', 'dummy', 'deprecated') OR guideline_rule_id IS NOT NULL",
                        name="status_needs_source"),
        CheckConstraint("value IS NOT NULL OR status IN ('unknown', 'deprecated')", name="null_is_unknown"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    template_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("template_versions.id", ondelete="CASCADE"))
    rule_key: Mapped[str] = mapped_column(Text)
    value: Mapped[Any] = mapped_column(JSONB, nullable=True)
    status: Mapped[RuleStatus] = mapped_column(pg_enum(RuleStatus, "rule_status"))
    guideline_rule_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("guideline_rules.id", ondelete="RESTRICT"))
    inherited_from_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("template_versions.id", ondelete="RESTRICT"))
    override_reason: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str | None] = mapped_column(Text)


class TemplateVersionExtends(Base):
    __tablename__ = "template_version_extends"
    __table_args__ = (CheckConstraint("child_version_id <> parent_version_id", name="not_self"),)
    child_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("template_versions.id", ondelete="CASCADE"), primary_key=True)
    parent_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("template_versions.id", ondelete="RESTRICT"), primary_key=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)


class TemplateApproval(Base):
    __tablename__ = "template_approvals"
    __table_args__ = (Index("ix_template_approvals_version", "template_version_id", text("decided_at DESC")),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    template_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("template_versions.id", ondelete="CASCADE"))
    reviewer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    decision: Mapped[ApprovalDecision] = mapped_column(pg_enum(ApprovalDecision, "approval_decision"))
    notes: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
