"""Render draf: PDF boleh dibuat walau dokumen belum lengkap (watermark DRAF, penanda data kosong)

Revision ID: 0012
Revises: 0011
"""

from collections.abc import Sequence

from alembic import op

revision: str = '0012'
down_revision: str | None = '0011'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TYPE render_kind ADD VALUE IF NOT EXISTS 'draft'")


def downgrade() -> None:
    # Nilai enum tidak dapat dihapus tanpa membuat ulang tipe; job draf lama tetap terbaca sebagai teks.
    pass
