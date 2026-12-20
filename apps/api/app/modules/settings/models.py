import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.encrypted import EncryptedJSONB


class AppSetting(Base):
    """Pengaturan sistem yang diubah super admin dari aplikasi (tanpa mengedit .env / restart).

    Nilai dienkripsi saat tersimpan (AES-256-GCM, kunci DOCUMENT_ENCRYPTION_KEYS) karena dapat berisi rahasia,
    mis. client secret Google."""

    __tablename__ = "app_settings"
    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[Any] = mapped_column(EncryptedJSONB)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())
    updated_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
