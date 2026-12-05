"""Pilot: feedback, indeks pembatasan laju di audit_logs

Revision ID: 0008
Revises: 0007
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0008'
down_revision: str | None = '0007'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ENUMS = [
    postgresql.ENUM("bug", "suggestion", "question", name="feedback_category"),
    postgresql.ENUM("new", "in_progress", "resolved", "dismissed", name="feedback_status"),
]
RATE_ACTIONS = "('auth.login_failed', 'user.registered', 'feedback.created')"


def upgrade() -> None:
    for e in ENUMS:
        e.create(op.get_bind())
    op.create_table(
        'feedback',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=True),
        sa.Column('document_id', sa.Uuid(), nullable=True),
        sa.Column('category', postgresql.ENUM(name='feedback_category', create_type=False), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('page_path', sa.Text(), nullable=True),
        sa.Column('context', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('status', postgresql.ENUM(name='feedback_status', create_type=False), nullable=False),
        sa.Column('admin_note', sa.Text(), nullable=True),
        sa.Column('handled_by', sa.Uuid(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('char_length(message) BETWEEN 1 AND 4000', name=op.f('ck_feedback_message_length')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_feedback_user_id_users'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_feedback_document_id_documents'),
                                ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['handled_by'], ['users.id'], name=op.f('fk_feedback_handled_by_users'),
                                ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback')),
    )
    op.create_index('ix_feedback_status', 'feedback', ['status', sa.literal_column('created_at DESC')])
    op.create_index('ix_audit_logs_rate', 'audit_logs', ['action', sa.literal_column('created_at DESC')],
                    postgresql_where=sa.text(f"action IN {RATE_ACTIONS}"))


def downgrade() -> None:
    op.drop_index('ix_audit_logs_rate', table_name='audit_logs')
    op.drop_index('ix_feedback_status', table_name='feedback')
    op.drop_table('feedback')
    for e in reversed(ENUMS):
        e.drop(op.get_bind())
