"""Reset password: password_reset_tokens, users.must_change_password, indeks laju diperluas

Revision ID: 0009
Revises: 0008
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0009'
down_revision: str | None = '0008'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_ACTIONS = "('auth.login_failed', 'user.registered', 'feedback.created')"
NEW_ACTIONS = "('auth.login_failed', 'user.registered', 'feedback.created', 'auth.password_reset_requested')"


def _rate_index(actions: str) -> None:
    op.drop_index('ix_audit_logs_rate', table_name='audit_logs')
    op.create_index('ix_audit_logs_rate', 'audit_logs', ['action', sa.literal_column('created_at DESC')],
                    postgresql_where=sa.text(f"action IN {actions}"))


def upgrade() -> None:
    op.add_column('users', sa.Column('must_change_password', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.create_table(
        'password_reset_tokens',
        sa.Column('id', sa.Text(), nullable=False),
        sa.Column('user_id', sa.Uuid(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('requested_ip', postgresql.INET(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_password_reset_tokens_user_id_users'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_password_reset_tokens')),
    )
    op.create_index('ix_password_reset_tokens_user', 'password_reset_tokens', ['user_id'])
    _rate_index(NEW_ACTIONS)


def downgrade() -> None:
    _rate_index(OLD_ACTIONS)
    op.drop_index('ix_password_reset_tokens_user', table_name='password_reset_tokens')
    op.drop_table('password_reset_tokens')
    op.drop_column('users', 'must_change_password')
