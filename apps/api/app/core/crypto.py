"""Kriptografi dokumen mahasiswa.

- Enkripsi saat tersimpan (at rest): isi dokumen dan revisi dienkripsi AES-256-GCM sebelum masuk PostgreSQL.
  Kebocoran salinan database (backup, dump, akses baca langsung) tidak membuka isi tugas akhir.
  Amplop: {"$enc": 1, "kid": <id kunci>, "n": <nonce>, "ct": <ciphertext+tag>} disimpan di kolom JSONB yang sama.
  Rotasi kunci: DOCUMENT_ENCRYPTION_KEYS berisi beberapa kunci (koma), yang pertama dipakai untuk menulis;
  yang lain hanya untuk membaca data lama sampai dienkripsi ulang (`python -m app.cli security-migrate`).
- Tanda tangan digital: setiap blok buku besar (app/modules/ledger) ditandatangani Ed25519. Kunci publik
  diumumkan di /api/v1/ledger/public-key sehingga pihak luar dapat memeriksa blok tanpa mempercayai server.

Kunci dibaca dari lingkungan (sama untuk API dan worker). Di development tanpa kunci, dipakai kunci turunan
tetap (TIDAK rahasia) agar `docker compose up` langsung jalan; produksi menolak start tanpa kunci asli.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from app.core.config import get_settings

ENVELOPE_MARK = "$enc"
_AAD = b"naskara:document-content:v1"
_DEV_SEED = b"naskara-development-only-not-secret"


class DecryptionError(RuntimeError):
    """Isi terenkripsi tidak dapat dibuka (kunci salah/hilang atau data diubah)."""


def b64e(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def key_id(key: bytes) -> str:
    return hashlib.sha256(b"kid:" + key).hexdigest()[:12]


def generate_secret() -> str:
    """32 byte acak dalam base64: dipakai untuk kunci enkripsi maupun kunci tanda tangan."""
    return b64e(os.urandom(32))


def _decode_key(text: str, name: str) -> bytes:
    """32 byte acak, ditulis sebagai base64 (generate-keys) atau 64 karakter hex (deploy/scripts/init.sh)."""
    text = text.strip()
    try:
        is_hex = len(text) == 64 and all(c in "0123456789abcdefABCDEF" for c in text)
        raw = bytes.fromhex(text) if is_hex else b64d(text)
    except ValueError as e:
        raise RuntimeError(f"{name} bukan base64/hex yang sah") from e
    if len(raw) != 32:
        raise RuntimeError(f"{name} harus 32 byte (base64 atau 64 karakter hex)")
    return raw


@dataclass(frozen=True)
class KeyRing:
    active: bytes
    by_id: dict[str, bytes]
    development_fallback: bool


@lru_cache
def keyring() -> KeyRing:
    s = get_settings()
    texts = [k for k in s.document_encryption_keys if k]
    if not texts:
        if s.environment == "production":
            raise RuntimeError("DOCUMENT_ENCRYPTION_KEYS wajib diisi di produksi")
        dev = hashlib.sha256(_DEV_SEED + b":enc").digest()
        return KeyRing(active=dev, by_id={key_id(dev): dev}, development_fallback=True)
    keys = [_decode_key(t, "DOCUMENT_ENCRYPTION_KEYS") for t in texts]
    return KeyRing(active=keys[0], by_id={key_id(k): k for k in keys}, development_fallback=False)


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def is_envelope(value: Any) -> bool:
    return isinstance(value, dict) and value.get(ENVELOPE_MARK) == 1 and "ct" in value


def encrypt_json(value: Any) -> dict[str, Any]:
    ring = keyring()
    nonce = os.urandom(12)
    ct = AESGCM(ring.active).encrypt(nonce, canonical_bytes(value), _AAD)
    return {ENVELOPE_MARK: 1, "alg": "A256GCM", "kid": key_id(ring.active), "n": b64e(nonce), "ct": b64e(ct)}


def decrypt_json(value: Any) -> Any:
    """Buka amplop; nilai lama yang belum terenkripsi dikembalikan apa adanya (migrasi bertahap)."""
    if not is_envelope(value):
        return value
    key = keyring().by_id.get(str(value.get("kid")))
    if key is None:
        raise DecryptionError(f"kunci enkripsi '{value.get('kid')}' tidak tersedia")
    try:
        plain = AESGCM(key).decrypt(b64d(value["n"]), b64d(value["ct"]), _AAD)
    except (InvalidTag, ValueError) as e:
        raise DecryptionError("isi terenkripsi rusak atau telah diubah") from e
    return json.loads(plain)


def needs_reencrypt(value: Any) -> bool:
    return not is_envelope(value) or value.get("kid") != key_id(keyring().active)


# --- tanda tangan ----------------------------------------------------------------------------------

@lru_cache
def signing_key() -> Ed25519PrivateKey:
    s = get_settings()
    if not s.ledger_signing_key:
        if s.environment == "production":
            raise RuntimeError("LEDGER_SIGNING_KEY wajib diisi di produksi")
        return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(_DEV_SEED + b":sign").digest())
    return Ed25519PrivateKey.from_private_bytes(_decode_key(s.ledger_signing_key, "LEDGER_SIGNING_KEY"))


def public_key_bytes(key: Ed25519PublicKey | None = None) -> bytes:
    return (key or signing_key().public_key()).public_bytes(Encoding.Raw, PublicFormat.Raw)


def signer_id() -> str:
    return hashlib.sha256(public_key_bytes()).hexdigest()[:16]


def sign(message: bytes) -> str:
    return b64e(signing_key().sign(message))


def verify_signature(message: bytes, signature_b64: str, public_key_raw: bytes | None = None) -> bool:
    try:
        pub = Ed25519PublicKey.from_public_bytes(public_key_raw) if public_key_raw else signing_key().public_key()
        pub.verify(b64d(signature_b64), message)
        return True
    except (InvalidSignature, ValueError):
        return False
