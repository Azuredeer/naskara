import os
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]


def schema_dir() -> Path:
    return Path(os.environ.get("USK_SCHEMA_DIR") or _REPO / "packages" / "schemas")


def layout_pack_dir() -> Path:
    return Path(os.environ.get("USK_LAYOUT_PACK_DIR") or _REPO / "services" / "renderer" / "layout_packs")
