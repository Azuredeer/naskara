"""Ekstraksi otomatis pedoman: guideline_sources, extraction_runs, sumber per aturan, metode document_style

Revision ID: 0011
Revises: 0010
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0011'
down_revision: str | None = '0010'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SOURCE_KIND = postgresql.ENUM("guideline_pdf", "template_pdf", "template_docx", name="source_kind")


def upgrade() -> None:
    # Nilai enum baru belum dipakai di transaksi ini (aman di PostgreSQL 12+).
    op.execute("ALTER TYPE extraction_method ADD VALUE IF NOT EXISTS 'document_style'")
    SOURCE_KIND.create(op.get_bind())
    op.add_column('guideline_rules', sa.Column('source_file_id', sa.Uuid(), nullable=True))
    op.add_column('guideline_rules', sa.Column('quote_check', sa.Text(), nullable=True))
    op.create_foreign_key(op.f('fk_guideline_rules_source_file_id_stored_files'), 'guideline_rules', 'stored_files',
                          ['source_file_id'], ['id'], ondelete='SET NULL')
    op.create_table(
        'guideline_sources',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('guideline_id', sa.Uuid(), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('kind', postgresql.ENUM(name='source_kind', create_type=False), nullable=False),
        sa.Column('file_id', sa.Uuid(), nullable=False),
        sa.Column('page_count', sa.Integer(), nullable=True),
        sa.Column('scanned_pages', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['guideline_id'], ['guidelines.id'], name=op.f('fk_guideline_sources_guideline_id_guidelines'),
                                ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['file_id'], ['stored_files.id'], name=op.f('fk_guideline_sources_file_id_stored_files'),
                                ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_guideline_sources')),
        sa.UniqueConstraint('guideline_id', 'position', name=op.f('uq_guideline_sources_guideline_position')),
    )
    op.create_table(
        'extraction_runs',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('guideline_id', sa.Uuid(), nullable=False),
        sa.Column('status', postgresql.ENUM(name='job_status', create_type=False), nullable=False),
        sa.Column('document_type', sa.Text(), nullable=False),
        sa.Column('variant', sa.Text(), nullable=True),
        sa.Column('model', sa.Text(), nullable=True),
        sa.Column('request_id', sa.Text(), nullable=True),
        sa.Column('input_tokens', sa.Integer(), nullable=True),
        sa.Column('output_tokens', sa.Integer(), nullable=True),
        sa.Column('cost_usd', sa.Numeric(10, 4), nullable=True),
        sa.Column('summary', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('template_version_id', sa.Uuid(), nullable=True),
        sa.Column('error_code', sa.Text(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('requested_by', sa.Uuid(), nullable=True),
        sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint('cost_usd IS NULL OR cost_usd >= 0', name=op.f('ck_extraction_runs_cost_non_negative')),
        sa.ForeignKeyConstraint(['guideline_id'], ['guidelines.id'], name=op.f('fk_extraction_runs_guideline_id_guidelines'),
                                ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['template_version_id'], ['template_versions.id'],
                                name=op.f('fk_extraction_runs_template_version_id_template_versions'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['requested_by'], ['users.id'], name=op.f('fk_extraction_runs_requested_by_users'),
                                ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_extraction_runs')),
    )
    op.create_index('ix_extraction_runs_guideline', 'extraction_runs',
                    ['guideline_id', sa.literal_column('requested_at DESC')])


def downgrade() -> None:
    op.drop_index('ix_extraction_runs_guideline', table_name='extraction_runs')
    op.drop_table('extraction_runs')
    op.drop_table('guideline_sources')
    op.drop_constraint(op.f('fk_guideline_rules_source_file_id_stored_files'), 'guideline_rules', type_='foreignkey')
    op.drop_column('guideline_rules', 'quote_check')
    op.drop_column('guideline_rules', 'source_file_id')
    SOURCE_KIND.drop(op.get_bind())
    # Nilai enum 'document_style' tidak dapat dihapus dari extraction_method tanpa membuat ulang tipe; dibiarkan.
