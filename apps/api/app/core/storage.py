"""Abstraksi object storage. File biner tidak masuk DB; DB menyimpan metadata di stored_files.

Backend `local` untuk development. Backend S3/MinIO ditambahkan di M5 dengan antarmuka yang sama,
sehingga tabel dan API tidak berubah.
"""

from functools import lru_cache
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class Storage(Protocol):
    bucket: str

    def put(self, key: str, data: bytes, content_type: str) -> None: ...

    def get(self, key: str) -> bytes: ...

    def delete(self, key: str) -> None: ...


class LocalStorage:
    def __init__(self, root: Path, bucket: str) -> None:
        self.root = root.resolve()
        self.bucket = bucket

    def _path(self, key: str) -> Path:
        path = (self.root / self.bucket / key).resolve()
        if not path.is_relative_to(self.root):  # cegah path traversal lewat key
            raise ValueError("storage key tidak valid")
        return path

    def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


@lru_cache
def get_storage() -> Storage:
    s = get_settings()
    return LocalStorage(Path(s.storage_local_dir), s.storage_bucket)
