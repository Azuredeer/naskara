"""Dokumen: documents, document_revisions, document_assets, bib_references, document_citations,
document_template_migrations + trigger C5 (hanya versi published) dan C7 (revisi append-only)

Revision ID: 0006
Revises: 0005
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0006'
down_revision: str | None = '0005'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


ENUMS = [
    postgresql.ENUM("active", "archived", name="document_status"),
    postgresql.ENUM("render", "periodic", "manual", "migration", "restore", name="revision_reason"),
    postgresql.ENUM("article", "book", "inproceedings", "thesis", "online", "report", name="reference_type"),
]

# C5: dokumen hanya boleh mengunci versi template yang published.
PINNED_GUARD = """
CREATE FUNCTION usk_document_template_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v_status version_status;
BEGIN
  SELECT status INTO v_status FROM template_versions WHERE id = NEW.template_version_id;
  IF v_status IS DISTINCT FROM 'published' THEN
    RAISE EXCEPTION 'dokumen hanya boleh memakai versi template published (status: %)', v_status
      USING ERRCODE = 'restrict_violation';
  END IF;
  RETURN NEW;
END;
$$;
"""


def upgrade() -> None:
    for e in ENUMS:
        e.create(op.get_bind())
    op.create_table('bib_references',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('owner_id', sa.Uuid(), nullable=False),
    sa.Column('type', postgresql.ENUM('article', 'book', 'inproceedings', 'thesis', 'online', 'report', name='reference_type', create_type=False), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('authors', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('year', sa.Integer(), nullable=False),
    sa.Column('container_title', sa.Text(), nullable=True),
    sa.Column('publisher', sa.Text(), nullable=True),
    sa.Column('volume', sa.Text(), nullable=True),
    sa.Column('issue', sa.Text(), nullable=True),
    sa.Column('pages', sa.Text(), nullable=True),
    sa.Column('doi', sa.Text(), nullable=True),
    sa.Column('url', sa.Text(), nullable=True),
    sa.Column('accessed_on', sa.Date(), nullable=True),
    sa.Column('extra', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name=op.f('fk_bib_references_owner_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_bib_references'))
    )
    op.create_index('ix_bib_references_owner', 'bib_references', ['owner_id'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('uq_bib_references_owner_doi', 'bib_references', ['owner_id', sa.literal_column('lower(doi)')], unique=True, postgresql_where=sa.text('doi IS NOT NULL AND deleted_at IS NULL'))
    op.create_table('documents',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('owner_id', sa.Uuid(), nullable=False),
    sa.Column('template_version_id', sa.Uuid(), nullable=False),
    sa.Column('study_program_id', sa.Uuid(), nullable=True),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('status', postgresql.ENUM('active', 'archived', name='document_status', create_type=False), nullable=False),
    sa.Column('schema_version', sa.Text(), nullable=False),
    sa.Column('content_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('head_version', sa.Integer(), nullable=False),
    sa.Column('last_saved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('head_version >= 1', name=op.f('ck_documents_head_version_positive')),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name=op.f('fk_documents_owner_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['study_program_id'], ['study_programs.id'], name=op.f('fk_documents_study_program_id_study_programs'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['template_version_id'], ['template_versions.id'], name=op.f('fk_documents_template_version_id_template_versions'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_documents'))
    )
    op.create_index('ix_documents_owner_updated', 'documents', ['owner_id', sa.literal_column('updated_at DESC')], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('ix_documents_template_version_id', 'documents', ['template_version_id'], unique=False)
    op.create_table('document_assets',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('file_id', sa.Uuid(), nullable=False),
    sa.Column('width_px', sa.Integer(), nullable=False),
    sa.Column('height_px', sa.Integer(), nullable=False),
    sa.Column('dpi', sa.Integer(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('width_px > 0 AND height_px > 0', name=op.f('ck_document_assets_dimensions_positive')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_document_assets_document_id_documents'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['file_id'], ['stored_files.id'], name=op.f('fk_document_assets_file_id_stored_files'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_document_assets'))
    )
    op.create_index('ix_document_assets_document_id', 'document_assets', ['document_id'], unique=False, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_table('document_citations',
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('node_id', sa.Text(), nullable=False),
    sa.Column('reference_id', sa.Uuid(), nullable=False),
    sa.Column('locator', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_document_citations_document_id_documents'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['reference_id'], ['bib_references.id'], name=op.f('fk_document_citations_reference_id_bib_references'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('document_id', 'node_id', 'reference_id', name=op.f('pk_document_citations'))
    )
    op.create_index('ix_document_citations_reference_id', 'document_citations', ['reference_id'], unique=False)
    op.create_table('document_revisions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('revision_no', sa.Integer(), nullable=False),
    sa.Column('head_version', sa.Integer(), nullable=False),
    sa.Column('content_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('content_sha256', sa.Text(), nullable=False),
    sa.Column('reason', postgresql.ENUM('render', 'periodic', 'manual', 'migration', 'restore', name='revision_reason', create_type=False), nullable=False),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("content_sha256 ~ '^[0-9a-f]{64}$'", name=op.f('ck_document_revisions_sha256_hex')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_document_revisions_created_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_document_revisions_document_id_documents'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_document_revisions')),
    sa.UniqueConstraint('document_id', 'revision_no', name=op.f('uq_document_revisions_document_id_revision_no'))
    )
    op.create_table('document_template_migrations',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('from_version_id', sa.Uuid(), nullable=False),
    sa.Column('to_version_id', sa.Uuid(), nullable=False),
    sa.Column('revision_before_id', sa.Uuid(), nullable=True),
    sa.Column('revision_after_id', sa.Uuid(), nullable=True),
    sa.Column('migrated_by', sa.Uuid(), nullable=True),
    sa.Column('migrated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_document_template_migrations_document_id_documents'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['from_version_id'], ['template_versions.id'], name=op.f('fk_document_template_migrations_from_version_id_template_versions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['migrated_by'], ['users.id'], name=op.f('fk_document_template_migrations_migrated_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['revision_after_id'], ['document_revisions.id'], name=op.f('fk_document_template_migrations_revision_after_id_document_revisions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['revision_before_id'], ['document_revisions.id'], name=op.f('fk_document_template_migrations_revision_before_id_document_revisions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['to_version_id'], ['template_versions.id'], name=op.f('fk_document_template_migrations_to_version_id_template_versions'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_document_template_migrations'))
    )
    op.execute(PINNED_GUARD)
    op.execute("CREATE TRIGGER documents_template_guard BEFORE INSERT OR UPDATE OF template_version_id ON documents "
               "FOR EACH ROW EXECUTE FUNCTION usk_document_template_guard()")
    op.execute("CREATE TRIGGER document_revisions_append_only BEFORE UPDATE OR DELETE ON document_revisions "
               "FOR EACH ROW EXECUTE FUNCTION usk_reject_mutation()")


def downgrade() -> None:
    op.drop_table('document_template_migrations')
    op.drop_table('document_revisions')
    op.drop_index('ix_document_citations_reference_id', table_name='document_citations')
    op.drop_table('document_citations')
    op.drop_index('ix_document_assets_document_id', table_name='document_assets', postgresql_where=sa.text('deleted_at IS NULL'))
    op.drop_table('document_assets')
    op.drop_index('ix_documents_template_version_id', table_name='documents')
    op.drop_index('ix_documents_owner_updated', table_name='documents', postgresql_where=sa.text('deleted_at IS NULL'))
    op.drop_table('documents')
    op.drop_index('uq_bib_references_owner_doi', table_name='bib_references', postgresql_where=sa.text('doi IS NOT NULL AND deleted_at IS NULL'))
    op.drop_index('ix_bib_references_owner', table_name='bib_references', postgresql_where=sa.text('deleted_at IS NULL'))
    op.drop_table('bib_references')
    op.execute("DROP FUNCTION usk_document_template_guard()")
    for e in reversed(ENUMS):
        e.drop(op.get_bind())
