import hashlib
import json
from typing import Any


def canonical_json(data: Any) -> str:
    """Serialisasi deterministik: kunci terurut, tanpa spasi, UTF-8 apa adanya."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def content_hash(data: Any) -> str:
    return hashlib.sha256(canonical_json(data).encode("utf-8")).hexdigest()
