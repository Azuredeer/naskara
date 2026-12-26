"""Ekspor sebagian: peta halaman per bagian dan pemotongan PDF."""

import io

import pytest
from pypdf import PdfReader, PdfWriter

from app.core.errors import AppError
from app.modules.rendering.service import excerpt_pdf, page_parts


def _pdf(n: int) -> bytes:
    w = PdfWriter()
    for i in range(n):
        w.add_blank_page(width=100 + i, height=100)   # lebar berbeda untuk mengenali halaman
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def test_page_parts_groups_pages_and_skips_empty_parts():
    parts = [{"id": "title_page", "label": "Sampul"}, {"id": "lot", "label": "Daftar tabel"},
             {"id": "sec-1", "label": "Bab 1"}]
    out = page_parts(parts, ["0", "2", "2", "2"])
    assert out == [{"id": "title_page", "label": "Sampul", "pages": [1]},
                   {"id": "sec-1", "label": "Bab 1", "pages": [2, 3, 4]}]
    assert page_parts(parts, []) == [] and page_parts(parts, ["-", "9"]) == []


def test_excerpt_keeps_only_chosen_pages_in_order():
    parts = [{"id": "a", "label": "A", "pages": [1]}, {"id": "b", "label": "B", "pages": [2, 3]},
             {"id": "c", "label": "C", "pages": [4]}]
    pdf = PdfReader(io.BytesIO(excerpt_pdf(_pdf(4), parts, ["c", "a"])))
    assert [float(p.mediabox.width) for p in pdf.pages] == [100, 103]
    with pytest.raises(AppError):
        excerpt_pdf(_pdf(4), parts, ["zzz"])
