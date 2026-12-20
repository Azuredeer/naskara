"""Buku besar berantai hash (ledger_blocks) dan cap waktu OpenTimestamps (ledger_anchors)

Isi dokumen dienkripsi lewat tipe kolom (tanpa perubahan skema); baris lama dienkripsi dan revisi/PDF lama
dicatat ke buku besar dengan `python -m app.cli security-migrate`.

Revision ID: 0014
Revises: 0013
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0014'
down_revision: str | None = '0013'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'ledger_blocks',
        sa.Column('seq', sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('document_id', sa.Uuid(), nullable=True),
        sa.Column('subject_id', sa.Uuid(), nullable=True),
        sa.Column('payload_sha256', sa.Text(), nullable=False),
        sa.Column('meta', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('prev_hash', sa.Text(), nullable=False),
        sa.Column('block_hash', sa.Text(), nullable=False),
        sa.Column('signature', sa.Text(), nullable=False),
        sa.Column('signer', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind IN ('genesis', 'revision', 'render')", name=op.f('ck_ledger_blocks_kind_known')),
        sa.CheckConstraint("block_hash ~ '^[0-9a-f]{64}$' AND prev_hash ~ '^[0-9a-f]{64}$'",
                           name=op.f('ck_ledger_blocks_hash_hex')),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_ledger_blocks_document_id_documents'),
                                ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('seq', name=op.f('pk_ledger_blocks')),
        sa.UniqueConstraint('block_hash', name=op.f('uq_ledger_blocks_block_hash')),
    )
    op.create_index('ix_ledger_blocks_document_id', 'ledger_blocks', ['document_id'])
    op.create_index('ix_ledger_blocks_payload_sha256', 'ledger_blocks', ['payload_sha256'])
    # Append-only di tingkat database: blok yang sudah tertulis tidak dapat diubah atau dihapus.
    op.execute("""
        CREATE FUNCTION ledger_blocks_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'ledger_blocks bersifat append-only'; END $$;
        CREATE TRIGGER ledger_blocks_no_change BEFORE UPDATE OR DELETE ON ledger_blocks
        FOR EACH ROW EXECUTE FUNCTION ledger_blocks_immutable();
    """)
    op.create_table(
        'ledger_anchors',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('block_seq', sa.BigInteger(), nullable=False),
        sa.Column('block_hash', sa.Text(), nullable=False),
        sa.Column('calendar', sa.Text(), nullable=True),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('proof', sa.LargeBinary(), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("status IN ('submitted', 'failed')", name=op.f('ck_ledger_anchors_status_known')),
        sa.ForeignKeyConstraint(['block_seq'], ['ledger_blocks.seq'],
                                name=op.f('fk_ledger_anchors_block_seq_ledger_blocks'), ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_ledger_anchors')),
    )


def downgrade() -> None:
    op.drop_table('ledger_anchors')
    op.execute("DROP TRIGGER IF EXISTS ledger_blocks_no_change ON ledger_blocks; "
               "DROP FUNCTION IF EXISTS ledger_blocks_immutable();")
    op.drop_index('ix_ledger_blocks_payload_sha256', table_name='ledger_blocks')
    op.drop_index('ix_ledger_blocks_document_id', table_name='ledger_blocks')
    op.drop_table('ledger_blocks')
