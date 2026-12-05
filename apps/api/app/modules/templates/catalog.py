"""Katalog bagian struktur untuk editor visual template (penyusunan manual dari peraturan kampus).

Setiap entri = bagian siap pakai (key, kind, render_as/source, judul, teks baku halaman khusus) yang kemudian
disesuaikan admin dengan peraturan kampusnya. Teks baku memakai placeholder {field} metadata dokumen; nama
fakultas/universitas sengaja berupa placeholder ({faculty}, {university}) agar tidak terkunci ke satu kampus.
Logo memakai aset institusi berkunci "logo" dari scope template atau scope di atasnya.
"""

from copy import deepcopy
from typing import Any

SECTIONS: list[dict[str, Any]] = [
    {"type": "cover", "label": "Sampul luar", "group": "Halaman awal", "repeatable": False,
     "description": "Sampul luar (bila berbeda dari halaman judul).",
     "item": {"key": "cover", "kind": "generated", "source": "cover", "required": False, "toc_title": None,
              "hide_page_number": True,
              "requires_metadata": ["title", "author", "student_id", "study_program", "faculty", "university",
                                    "month", "year"],
              "params": {"doc_type": "SKRIPSI", "by_label": "Oleh:", "logo_asset": "logo",
                         "institution_lines": ["Program Studi {study_program}", "{faculty}", "{university}",
                                               "{month}, {year}"]}}},
    {"type": "title_page", "label": "Halaman judul", "group": "Halaman awal", "repeatable": False,
     "description": "Judul, jenis dokumen, kalimat tujuan, nama & NPM, logo, blok institusi.",
     "item": {"key": "title_page", "kind": "generated", "source": "title_page", "required": True,
              "toc_title": "Halaman Judul", "hide_page_number": True,
              "requires_metadata": ["title", "author", "student_id", "degree", "study_program", "faculty",
                                    "university", "month", "year"],
              "params": {"doc_type": "SKRIPSI",
                         "purpose": "Diajukan untuk memenuhi salah satu syarat\nguna memperoleh gelar {degree}",
                         "by_label": "Oleh:", "logo_asset": "logo",
                         "institution_lines": ["Program Studi {study_program}", "{faculty}", "{university}",
                                               "{month}, {year}"]}}},
    {"type": "approval_page", "label": "Halaman pengesahan", "group": "Halaman awal", "repeatable": False,
     "description": "Identitas, tanda tangan pembimbing dan pimpinan, tanggal.",
     "item": {"key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
              "toc_title": "Halaman Pengesahan", "hide_page_number": True,
              "requires_metadata": ["title", "author", "student_id", "study_program", "supervisors.0.name"],
              "params": {"heading": "LEMBAR PENGESAHAN", "by_label": "Oleh",
                         "identity": ["Nama|{author}", "NPM|{student_id}", "Program Studi|{study_program}"],
                         "approve_label": "Menyetujui:",
                         "signatures_1": ["Pembimbing I,|{supervisors.0.name}|NIP. {supervisors.0.nip}",
                                          "Pembimbing II,|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
                         "acknowledge_label": "Mengetahui:",
                         "signatures_2": ["Ketua Program Studi {study_program},|{program_coordinator.name}|"
                                          "NIP. {program_coordinator.nip}"],
                         "footer": ["Tanggal Lulus: {passed_date}"]}}},
    {"type": "statement", "label": "Pernyataan (bebas plagiasi/keaslian)", "group": "Halaman awal",
     "repeatable": False, "description": "Pernyataan keaslian dengan identitas dan tanda tangan mahasiswa.",
     "item": {"key": "plagiarism_statement", "kind": "generated", "source": "statement", "required": True,
              "title": "PERNYATAAN KEASLIAN", "toc_title": None, "hide_page_number": True,
              "requires_metadata": ["author", "student_id", "study_program", "title", "signed_date"],
              "params": {"intro": "Saya yang bertanda tangan di bawah ini,",
                         "identity": ["Nama|{author}", "NPM|{student_id}", "Program Studi|{study_program}",
                                      "Judul|{title}"],
                         "paragraphs": ["Menyatakan dengan sesungguhnya bahwa karya tulis ini adalah hasil karya "
                                        "saya sendiri dan bebas plagiasi."],
                         "place_date": "{city}, {signed_date}", "closing_label": "Yang menyatakan,",
                         "signer_name": "{author}", "signer_id": "NPM. {student_id}"}}},
    {"type": "declaration", "label": "Deklarasi / persembahan", "group": "Halaman awal", "repeatable": False,
     "description": "Halaman yang ditulis mahasiswa, tanpa nomor bab.",
     "item": {"key": "declaration", "kind": "editable", "render_as": "unnumbered_chapter", "title": "DEKLARASI",
              "title_locked": True, "toc_title": None, "hide_page_number": True, "required": False,
              "min": 0, "max": 1}},
    {"type": "abstract_id", "label": "Abstrak (Indonesia)", "group": "Halaman awal", "repeatable": False,
     "description": "Abstrak dengan kata kunci (diisi di Data dokumen).",
     "item": {"key": "abstract_id", "kind": "editable", "render_as": "abstract", "title": "ABSTRAK",
              "title_locked": True, "toc_title": "Abstrak", "required": True, "min": 1, "max": 1,
              "requires_metadata": ["keywords_id"], "params": {"keywords_field": "keywords_id"}}},
    {"type": "abstract_en", "label": "Abstract (Inggris)", "group": "Halaman awal", "repeatable": False,
     "description": "Abstrak bahasa Inggris dengan keywords.",
     "item": {"key": "abstract_en", "kind": "editable", "render_as": "abstract", "title": "ABSTRACT",
              "title_locked": True, "toc_title": "Abstract", "required": True, "min": 1, "max": 1,
              "requires_metadata": ["keywords_en"], "params": {"keywords_field": "keywords_en"}}},
    {"type": "foreword", "label": "Kata pengantar", "group": "Halaman awal", "repeatable": False,
     "description": "Ditulis mahasiswa.",
     "item": {"key": "foreword", "kind": "editable", "render_as": "unnumbered_chapter", "title": "KATA PENGANTAR",
              "title_locked": True, "toc_title": "Kata Pengantar", "required": True, "min": 1, "max": 1}},
    {"type": "toc", "label": "Daftar isi", "group": "Daftar", "repeatable": False, "description": "Dibuat otomatis.",
     "item": {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "Daftar Isi"}},
    {"type": "lot", "label": "Daftar tabel", "group": "Daftar", "repeatable": False,
     "description": "Dibuat otomatis bila jumlah tabel mencapai batas minimal.",
     "item": {"key": "lot", "kind": "generated", "source": "list_of_tables", "toc_title": "Daftar Tabel",
              "min_items": 1}},
    {"type": "lof", "label": "Daftar gambar", "group": "Daftar", "repeatable": False,
     "description": "Dibuat otomatis bila jumlah gambar mencapai batas minimal.",
     "item": {"key": "lof", "kind": "generated", "source": "list_of_figures", "toc_title": "Daftar Gambar",
              "min_items": 1}},
    {"type": "loa", "label": "Daftar lampiran", "group": "Daftar", "repeatable": False,
     "description": "Dibuat otomatis bila ada lampiran.",
     "item": {"key": "loa", "kind": "generated", "source": "list_of_appendices", "toc_title": "Daftar Lampiran",
              "min_items": 1}},
    {"type": "chapter", "label": "Bab", "group": "Isi", "repeatable": True,
     "description": "Bab bernomor (BAB I, II, ...). Atur judul dan subjudul wajib sesuai peraturan.",
     "item": {"key": "chapter_{n}", "kind": "editable", "render_as": "chapter", "title": "JUDUL BAB",
              "title_locked": True, "required": True, "min": 1, "max": 1, "default_headings": []}},
    {"type": "bibliography", "label": "Daftar pustaka", "group": "Akhir", "repeatable": False,
     "description": "Dibuat otomatis dari referensi yang dikutip.",
     "item": {"key": "bibliography", "kind": "generated", "source": "bibliography", "required": True,
              "toc_title": "DAFTAR PUSTAKA"}},
    {"type": "glossary", "label": "Daftar istilah", "group": "Akhir", "repeatable": False,
     "description": "Opsional, ditulis mahasiswa.",
     "item": {"key": "glossary", "kind": "editable", "render_as": "unnumbered_chapter", "title": "DAFTAR ISTILAH",
              "title_locked": True, "toc_title": "DAFTAR ISTILAH", "required": False, "min": 0, "max": 1}},
    {"type": "appendix", "label": "Lampiran", "group": "Akhir", "repeatable": False,
     "description": "Lampiran 1, 2, ... (mahasiswa dapat menambah banyak).",
     "item": {"key": "appendix", "kind": "editable", "render_as": "appendix", "toc_title": "LAMPIRAN",
              "repeatable": True, "min": 0, "max": None}},
    {"type": "biodata", "label": "Biodata / riwayat hidup", "group": "Akhir", "repeatable": False,
     "description": "Ditulis mahasiswa.",
     "item": {"key": "biodata", "kind": "editable", "render_as": "unnumbered_chapter", "title": "BIODATA",
              "title_locked": True, "toc_title": None, "required": False, "min": 0, "max": 1}},
]


def catalog() -> list[dict[str, Any]]:
    return deepcopy(SECTIONS)


def strip_sources(structure: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Salinan struktur sebagai KERANGKA untuk cakupan lain: rujukan halaman/kutipan template asal dihapus
    (rujukan itu milik peraturan kampus lain) agar admin menautkan ke peraturannya sendiri."""
    out = []
    for item in deepcopy(structure or []):
        item.pop("source_ref", None)
        out.append(item)
    return out
