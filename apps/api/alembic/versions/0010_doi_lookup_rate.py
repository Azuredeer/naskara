"""Indeks pembatasan laju mencakup pencarian DOI (references.doi_lookup)

Revision ID: 0010
Revises: 0009
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0010'
down_revision: str | None = '0009'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD = "('auth.login_failed', 'user.registered', 'feedback.created', 'auth.password_reset_requested')"
NEW = ("('auth.login_failed', 'user.registered', 'feedback.created', 'auth.password_reset_requested', "
       "'references.doi_lookup')")


def _rate_index(actions: str) -> None:
    op.drop_index('ix_audit_logs_rate', table_name='audit_logs')
    op.create_index('ix_audit_logs_rate', 'audit_logs', ['action', sa.literal_column('created_at DESC')],
                    postgresql_where=sa.text(f"action IN {actions}"))


def upgrade() -> None:
    _rate_index(NEW)


def downgrade() -> None:
    _rate_index(OLD)
