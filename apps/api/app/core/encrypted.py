"""Kolom JSONB yang dienkripsi transparan (AES-256-GCM, app/core/crypto.py).

Kode aplikasi tetap membaca/menulis dict biasa; database hanya melihat amplop terenkripsi. Baris lama yang
belum terenkripsi tetap terbaca dan dienkripsi saat disimpan berikutnya atau lewat `app.cli security-migrate`.
"""

from typing import Any

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import TypeDecorator

from app.core.crypto import decrypt_json, encrypt_json, is_envelope


class EncryptedJSONB(TypeDecorator[Any]):
    impl = JSONB
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> Any:
        if value is None or is_envelope(value):
            return value
        return encrypt_json(value)

    def process_result_value(self, value: Any, dialect: Any) -> Any:
        return None if value is None else decrypt_json(value)
