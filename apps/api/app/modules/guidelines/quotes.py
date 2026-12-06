"""Pemeriksaan kutipan aturan terhadap teks asli dokumen peraturan (tanpa AI).

Setiap aturan pedoman mencatat halaman & kutipan sumbernya; pemeriksaan ini memastikan kutipan yang diketik/
disalin admin benar-benar ada di halaman tersebut.

Status:
- verified        kutipan ditemukan di halaman yang disebut
- page_corrected  ditemukan di halaman lain; nomor halaman diperbaiki
- unverifiable    halaman hasil scan (tanpa teks); harus diperiksa manusia dari gambar halaman
- not_found       tidak ditemukan di dokumen; nilai tidak boleh dipercaya tanpa pemeriksaan
"""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from app.modules.guidelines.sources import SourceDoc, normalize

MIN_RATIO = 0.85          # bagian kutipan yang harus cocok berurutan (toleransi spasi/pemenggalan)
MIN_QUOTE_CHARS = 8
NEAR = 3                  # pencarian fuzzy di halaman sekitar halaman yang disebut


@dataclass(frozen=True)
class QuoteCheck:
    status: str
    page: int | None


# Elipsis dalam kutipan ("BAB I ... BAB V") = bagian yang dilewati: setiap potongan harus ada, berurutan.
_ELLIPSIS = re.compile(r"\s*(?:\.\.\.+|…)\s*")


def _parts(quote: str) -> list[str]:
    return [p for p in _ELLIPSIS.split(quote) if p.strip()]


def _exact(page_text: str, parts: list[str]) -> bool:
    pos = 0
    for part in parts:
        i = page_text.find(part, pos)
        if i < 0:
            return False
        pos = i + len(part)
    return True


def _fuzzy_part(page_text: str, part: str) -> bool:
    if part in page_text:
        return True
    if len(part) < 20:
        return False
    # Cocokkan blok-blok yang sama berurutan; potongan dianggap ada bila sebagian besar karakternya tertutup.
    m = SequenceMatcher(None, page_text, part, autojunk=False)
    matched = sum(b.size for b in m.get_matching_blocks() if b.size >= 4)
    return matched / len(part) >= MIN_RATIO


def _contains(page_text: str, parts: list[str]) -> bool:
    # Kutipan berelipsis sengaja dipotong admin: potongan harus persis & berurutan. Toleransi (spasi, pemenggalan)
    # hanya untuk kutipan utuh.
    if len(parts) > 1:
        return _exact(page_text, parts)
    return _fuzzy_part(page_text, parts[0])


def check_quote(doc: SourceDoc, page: int | None, quote: str, page_offset: int = 0) -> QuoteCheck:
    """`page_offset`: selisih halaman tercetak → halaman fisik PDF (mis. 12 halaman romawi di depan). Halaman yang
    dikembalikan selalu halaman FISIK berkas (yang dibuka penampil PDF)."""
    q = normalize(quote or "")
    parts = _parts(q)
    if len(q) < MIN_QUOTE_CHARS or not parts:
        return QuoteCheck("not_found", page)
    pages = [normalize(t) for t in doc.pages]
    if page is not None and page_offset:
        page = page + page_offset
    if page is not None and 1 <= page <= len(pages):
        if page in doc.scanned_pages:
            return QuoteCheck("unverifiable", page)
        if _contains(pages[page - 1], parts):
            return QuoteCheck("verified", page)
    # Halaman tercetak sering berbeda dari halaman PDF: cari di halaman lain, yang terdekat dulu.
    # Pencocokan persis murah → semua halaman; pencocokan fuzzy mahal → hanya ±NEAR halaman.
    order = sorted(range(1, len(pages) + 1), key=lambda p: abs(p - (page or 1)))
    for p in order:
        if p != page and p not in doc.scanned_pages and _exact(pages[p - 1], parts):
            return QuoteCheck("page_corrected", p)
    if page is not None:
        for p in order[: 2 * NEAR + 1]:
            if p != page and p not in doc.scanned_pages and _contains(pages[p - 1], parts):
                return QuoteCheck("page_corrected", p)
    if doc.mostly_scanned:
        return QuoteCheck("unverifiable", page)
    return QuoteCheck("not_found", page)
