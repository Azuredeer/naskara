"""Abstraksi object storage. File biner tidak masuk DB; DB menyimpan metadata di stored_files.

Backend `local` (development tanpa Docker) dan `s3` (MinIO di docker-compose, S3 di produksi) memakai
antarmuka yang sama, sehingga tabel dan API tidak berubah.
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


class S3Storage:
    """S3/MinIO. Bucket dibuat bila belum ada (development); di produksi bucket disiapkan operator."""

    def __init__(self, bucket: str, *, endpoint_url: str | None, region: str, access_key: str | None,
                 secret_key: str | None) -> None:
        import boto3
        from botocore.config import Config

        self.bucket = bucket
        self._client = boto3.client("s3", endpoint_url=endpoint_url, region_name=region,
                                    aws_access_key_id=access_key, aws_secret_access_key=secret_key,
                                    config=Config(signature_version="s3v4", s3={"addressing_style": "path"}))
        self._ready = False

    def _ensure_bucket(self) -> None:
        if self._ready:
            return
        from botocore.exceptions import ClientError

        try:
            self._client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self._client.create_bucket(Bucket=self.bucket)
        self._ready = True

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self._ensure_bucket()
        self._client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def get(self, key: str) -> bytes:
        return self._client.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def delete(self, key: str) -> None:
        self._client.delete_object(Bucket=self.bucket, Key=key)


@lru_cache
def get_storage() -> Storage:
    s = get_settings()
    if s.storage_backend == "s3":
        return S3Storage(s.storage_bucket, endpoint_url=s.s3_endpoint_url, region=s.s3_region,
                         access_key=s.s3_access_key, secret_key=s.s3_secret_key)
    return LocalStorage(Path(s.storage_local_dir), s.storage_bucket)
