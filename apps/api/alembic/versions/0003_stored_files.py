"""stored_files: metadata file di object storage

Revision ID: 0003
Revises: 0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

file_purpose = pg.ENUM("guideline", "document_asset", "institution_asset", "render_pdf", "render_log",
                       name="file_purpose", create_type=False)


def upgrade() -> None:
    file_purpose.create(op.get_bind())
    op.create_table(
        "stored_files",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("bucket", sa.Text, nullable=False),
        sa.Column("storage_key", sa.Text, nullable=False),
        sa.Column("purpose", file_purpose, nullable=False),
        sa.Column("mime_type", sa.Text, nullable=False),
        sa.Column("size_bytes", sa.BigInteger, nullable=False),
        sa.Column("sha256", sa.Text, nullable=False),
        sa.Column("original_filename", sa.Text),
        sa.Column("uploaded_by", sa.Uuid, sa.ForeignKey("users.id", ondelete="SET NULL",
                  name="fk_stored_files_uploaded_by_users")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("storage_key", name="uq_stored_files_storage_key"),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_stored_files_sha256_hex"),
        sa.CheckConstraint("size_bytes >= 0", name="ck_stored_files_size_non_negative"),
    )


def downgrade() -> None:
    op.drop_table("stored_files")
    file_purpose.drop(op.get_bind())
