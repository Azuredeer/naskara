"""Penyusunan template manual dari peraturan: guideline_sources (beberapa berkas per pedoman), berkas & hasil
pemeriksaan kutipan per aturan, metode document_style (usulan nilai dari style template Word)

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


def downgrade() -> None:
    op.drop_table('guideline_sources')
    op.drop_constraint(op.f('fk_guideline_rules_source_file_id_stored_files'), 'guideline_rules', type_='foreignkey')
    op.drop_column('guideline_rules', 'quote_check')
    op.drop_column('guideline_rules', 'source_file_id')
    SOURCE_KIND.drop(op.get_bind())
    # Nilai enum 'document_style' tidak dapat dihapus dari extraction_method tanpa membuat ulang tipe; dibiarkan.
