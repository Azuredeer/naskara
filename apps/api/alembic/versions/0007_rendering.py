"""Rendering: render_jobs, render_outputs

Revision ID: 0007
Revises: 0006
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0007'
down_revision: str | None = '0006'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


ENUMS = [
    postgresql.ENUM("preview", "export", name="render_kind"),
    postgresql.ENUM("queued", "running", "succeeded", "failed", "cancelled", name="job_status"),
]


def upgrade() -> None:
    for e in ENUMS:
        e.create(op.get_bind())
    op.create_table('render_jobs',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('revision_id', sa.Uuid(), nullable=False),
    sa.Column('template_version_id', sa.Uuid(), nullable=False),
    sa.Column('kind', postgresql.ENUM('preview', 'export', name='render_kind', create_type=False), nullable=False),
    sa.Column('status', postgresql.ENUM('queued', 'running', 'succeeded', 'failed', 'cancelled', name='job_status', create_type=False), nullable=False),
    sa.Column('cache_key', sa.Text(), nullable=False),
    sa.Column('engine', sa.Text(), nullable=False),
    sa.Column('attempt', sa.Integer(), nullable=False),
    sa.Column('error_code', sa.Text(), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('error_node_id', sa.Text(), nullable=True),
    sa.Column('worker_id', sa.Text(), nullable=True),
    sa.Column('requested_by', sa.Uuid(), nullable=True),
    sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("cache_key ~ '^[0-9a-f]{64}$'", name=op.f('ck_render_jobs_cache_key_hex')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_render_jobs_document_id_documents'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['requested_by'], ['users.id'], name=op.f('fk_render_jobs_requested_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['revision_id'], ['document_revisions.id'], name=op.f('fk_render_jobs_revision_id_document_revisions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['template_version_id'], ['template_versions.id'], name=op.f('fk_render_jobs_template_version_id_template_versions'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_render_jobs'))
    )
    op.create_index('ix_render_jobs_document', 'render_jobs', ['document_id', sa.literal_column('requested_at DESC')], unique=False)
    op.create_index('ix_render_jobs_queue', 'render_jobs', ['status', 'requested_at'], unique=False, postgresql_where=sa.text("status IN ('queued', 'running')"))
    op.create_table('render_outputs',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('render_job_id', sa.Uuid(), nullable=False),
    sa.Column('pdf_file_id', sa.Uuid(), nullable=False),
    sa.Column('log_file_id', sa.Uuid(), nullable=True),
    sa.Column('cache_key', sa.Text(), nullable=False),
    sa.Column('page_count', sa.Integer(), nullable=False),
    sa.Column('renderer_version', sa.Text(), nullable=False),
    sa.Column('engine', sa.Text(), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['log_file_id'], ['stored_files.id'], name=op.f('fk_render_outputs_log_file_id_stored_files'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['pdf_file_id'], ['stored_files.id'], name=op.f('fk_render_outputs_pdf_file_id_stored_files'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['render_job_id'], ['render_jobs.id'], name=op.f('fk_render_outputs_render_job_id_render_jobs'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_render_outputs')),
    sa.UniqueConstraint('render_job_id', name=op.f('uq_render_outputs_render_job_id'))
    )
    op.create_index('ix_render_outputs_cache', 'render_outputs', ['cache_key', 'expires_at'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_render_outputs_cache', table_name='render_outputs')
    op.drop_table('render_outputs')
    op.drop_index('ix_render_jobs_queue', table_name='render_jobs', postgresql_where=sa.text("status IN ('queued', 'running')"))
    op.drop_index('ix_render_jobs_document', table_name='render_jobs')
    op.drop_table('render_jobs')
    for e in reversed(ENUMS):
        e.drop(op.get_bind())
