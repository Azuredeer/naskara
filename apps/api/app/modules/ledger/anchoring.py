"""Pencapan berkala ke blockchain Bitcoin (OpenTimestamps), berjalan di proses API.

Worker render sengaja tanpa akses internet, jadi tugas ini ada di API. Utas latar memeriksa setiap beberapa menit;
kunci advisory di database mencegah beberapa proses API mencap bersamaan. Tidak perlu diatur admin.
"""

import logging
import threading

from app.core.config import get_settings
from app.core.db import _session_factory
from app.modules.ledger import service

log = logging.getLogger("naskara.ledger")
CHECK_EVERY_S = 300


def run_once() -> bool:
    db = _session_factory()()
    try:
        a = service.anchor_head(db, get_settings())
        db.commit()
        return a is not None
    except Exception:  # noqa: BLE001 - jangan pernah menjatuhkan API karena jaringan/kalender
        db.rollback()
        log.exception("pencapan buku besar gagal")
        return False
    finally:
        db.close()


def start(stop: threading.Event) -> threading.Thread | None:
    s = get_settings()
    if s.environment == "test" or not s.opentimestamps_enabled:
        return None

    def loop() -> None:
        delay = 30  # pemeriksaan pertama segera setelah start, lalu berkala
        while not stop.wait(delay):
            run_once()
            delay = CHECK_EVERY_S

    t = threading.Thread(target=loop, name="naskara-anchor", daemon=True)
    t.start()
    return t
