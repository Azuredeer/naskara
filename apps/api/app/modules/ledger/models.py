"""Buku besar berantai hash (blockchain privat) untuk keaslian dokumen mahasiswa.

Setiap blok mencatat sidik jari (SHA-256) sebuah revisi dokumen atau PDF yang dibuat, hash blok sebelumnya, dan
tanda tangan Ed25519 server. Mengubah satu blok lama mengubah hash-nya sehingga semua blok sesudahnya tidak cocok
lagi. Secara berkala hash blok teratas dicap waktu ke blockchain Bitcoin lewat OpenTimestamps (LedgerAnchor),
sehingga urutan dan waktu catatan dapat dibuktikan tanpa harus mempercayai server ini.

Isi dokumen TIDAK pernah masuk buku besar maupun blockchain publik: hanya hash.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, LargeBinary, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAt
from app.core.ids import uuid7


class LedgerBlock(Base):
    """Append-only. Urutan dijaga kunci advisory saat menambah blok (service.append)."""

    __tablename__ = "ledger_blocks"
    __table_args__ = (
        CheckConstraint("kind IN ('genesis', 'revision', 'render')", name="kind_known"),
        CheckConstraint("block_hash ~ '^[0-9a-f]{64}$' AND prev_hash ~ '^[0-9a-f]{64}$'", name="hash_hex"),
        Index("ix_ledger_blocks_document_id", "document_id"),
        Index("ix_ledger_blocks_payload_sha256", "payload_sha256"),
    )
    seq: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    kind: Mapped[str] = mapped_column(Text)
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("documents.id", ondelete="RESTRICT"))
    subject_id: Mapped[uuid.UUID | None] = mapped_column()
    payload_sha256: Mapped[str] = mapped_column(Text)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    prev_hash: Mapped[str] = mapped_column(Text)
    block_hash: Mapped[str] = mapped_column(Text, unique=True)
    signature: Mapped[str] = mapped_column(Text)
    signer: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LedgerAnchor(CreatedAt, Base):
    """Cap waktu OpenTimestamps untuk hash satu blok (yang menjamin semua blok sebelumnya)."""

    __tablename__ = "ledger_anchors"
    __table_args__ = (CheckConstraint("status IN ('submitted', 'failed')", name="status_known"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid7)
    block_seq: Mapped[int] = mapped_column(ForeignKey("ledger_blocks.seq", ondelete="RESTRICT"))
    block_hash: Mapped[str] = mapped_column(Text)
    calendar: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    proof: Mapped[bytes | None] = mapped_column(LargeBinary)  # timestamp dari kalender (format OpenTimestamps)
    error: Mapped[str | None] = mapped_column(Text)
