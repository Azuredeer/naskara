"""Pedoman: guidelines, guideline_rules, guideline_issues, institution_assets

Revision ID: 0004
Revises: 0003
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ENUMS = [
    postgresql.ENUM("draft", "active", "superseded", "archived", name="guideline_status"),
    postgresql.ENUM("manual", "ai_assisted", name="extraction_method"),
    postgresql.ENUM("unknown", "extracted", "verified", "approved", "deprecated", "dummy", name="rule_status"),
    postgresql.ENUM("open", "provisional", "resolved", name="issue_status"),
]


def upgrade() -> None:
    for e in ENUMS:
        e.create(op.get_bind())
    op.create_table('guidelines',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('scope_type', postgresql.ENUM('global', 'university', 'faculty', 'study_program', name='scope_type', create_type=False), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=True),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('issuer', sa.Text(), nullable=True),
    sa.Column('document_number', sa.Text(), nullable=True),
    sa.Column('issued_on', sa.Date(), nullable=True),
    sa.Column('effective_from', sa.Date(), nullable=True),
    sa.Column('supersedes_id', sa.Uuid(), nullable=True),
    sa.Column('status', postgresql.ENUM('draft', 'active', 'superseded', 'archived', name='guideline_status', create_type=False), nullable=False),
    sa.Column('file_id', sa.Uuid(), nullable=True),
    sa.Column('page_count', sa.Integer(), nullable=True),
    sa.Column('printed_page_offset', sa.Integer(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('uploaded_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(scope_type = 'global') = (scope_id IS NULL)", name=op.f('ck_guidelines_scope_consistent')),
    sa.ForeignKeyConstraint(['file_id'], ['stored_files.id'], name=op.f('fk_guidelines_file_id_stored_files'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['supersedes_id'], ['guidelines.id'], name=op.f('fk_guidelines_supersedes_id_guidelines'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], name=op.f('fk_guidelines_uploaded_by_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_guidelines')),
    sa.UniqueConstraint('code', name=op.f('uq_guidelines_code'))
    )
    op.create_table('guideline_issues',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('guideline_id', sa.Uuid(), nullable=False),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('pages', sa.ARRAY(sa.Integer()), nullable=True),
    sa.Column('location', sa.Text(), nullable=True),
    sa.Column('proposed_resolution', sa.Text(), nullable=True),
    sa.Column('decision', sa.Text(), nullable=True),
    sa.Column('status', postgresql.ENUM('open', 'provisional', 'resolved', name='issue_status', create_type=False), nullable=False),
    sa.Column('decided_by', sa.Uuid(), nullable=True),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_guideline_issues_decided_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['guideline_id'], ['guidelines.id'], name=op.f('fk_guideline_issues_guideline_id_guidelines'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_guideline_issues')),
    sa.UniqueConstraint('guideline_id', 'code', name=op.f('uq_guideline_issues_guideline_id_code'))
    )
    op.create_table('guideline_rules',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('guideline_id', sa.Uuid(), nullable=False),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('rule_key', sa.Text(), nullable=False),
    sa.Column('candidate_value', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('source_page', sa.Integer(), nullable=True),
    sa.Column('source_quote', sa.Text(), nullable=True),
    sa.Column('extraction_method', postgresql.ENUM('manual', 'ai_assisted', name='extraction_method', create_type=False), nullable=False),
    sa.Column('confidence', sa.Numeric(precision=3, scale=2), nullable=True),
    sa.Column('status', postgresql.ENUM('unknown', 'extracted', 'verified', 'approved', 'deprecated', 'dummy', name='rule_status', create_type=False), nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('verified_by', sa.Uuid(), nullable=True),
    sa.Column('verified_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('approved_by', sa.Uuid(), nullable=True),
    sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status <> 'approved' OR (approved_by IS NOT NULL AND approved_at IS NOT NULL)", name=op.f('ck_guideline_rules_approved_has_approver')),
    sa.CheckConstraint("status <> 'approved' OR candidate_value IS NOT NULL", name=op.f('ck_guideline_rules_approved_has_value')),
    sa.CheckConstraint("status NOT IN ('verified', 'approved') OR (verified_by IS NOT NULL AND verified_at IS NOT NULL)", name=op.f('ck_guideline_rules_verified_has_verifier')),
    sa.CheckConstraint('confidence IS NULL OR (confidence >= 0 AND confidence <= 1)', name=op.f('ck_guideline_rules_confidence_range')),
    sa.ForeignKeyConstraint(['approved_by'], ['users.id'], name=op.f('fk_guideline_rules_approved_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_guideline_rules_created_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['guideline_id'], ['guidelines.id'], name=op.f('fk_guideline_rules_guideline_id_guidelines'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['verified_by'], ['users.id'], name=op.f('fk_guideline_rules_verified_by_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_guideline_rules')),
    sa.UniqueConstraint('code', name=op.f('uq_guideline_rules_code'))
    )
    op.create_index('ix_guideline_rules_guideline_id_rule_key', 'guideline_rules', ['guideline_id', 'rule_key'], unique=False)
    op.create_table('institution_assets',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('scope_type', postgresql.ENUM('global', 'university', 'faculty', 'study_program', name='scope_type', create_type=False), nullable=False),
    sa.Column('scope_id', sa.Uuid(), nullable=True),
    sa.Column('asset_key', sa.Text(), nullable=False),
    sa.Column('file_id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("(scope_type = 'global') = (scope_id IS NULL)", name=op.f('ck_institution_assets_scope_consistent')),
    sa.ForeignKeyConstraint(['file_id'], ['stored_files.id'], name=op.f('fk_institution_assets_file_id_stored_files'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_institution_assets'))
    )
    op.create_index('uq_institution_assets_scope_key', 'institution_assets', ['scope_type', 'scope_id', 'asset_key'], unique=True, postgresql_nulls_not_distinct=True)


def downgrade() -> None:
    for t in ("institution_assets", "guideline_rules", "guideline_issues", "guidelines"):
        op.drop_table(t)
    for e in reversed(ENUMS):
        e.drop(op.get_bind())
