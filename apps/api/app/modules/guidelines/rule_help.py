"""Panduan rule registry untuk admin yang menyusun template secara manual dari peraturan kampus.

rule-registry.json hanya memuat tipe & batas. Di sini: arti tiap kunci (bahasa Indonesia) dan kelompoknya,
dipakai form pengisian aturan berkelompok di halaman admin. Kunci tanpa deskripsi tetap tampil (deskripsi kosong).
"""

from typing import Any

from uskcore.validate import registry

GROUPS: list[tuple[str, str]] = [
    ("document", "Dokumen"), ("page", "Halaman & margin"), ("typography", "Huruf & spasi isi"),
    ("paragraph", "Paragraf"), ("heading", "Judul bab & subjudul"), ("spacing", "Jarak"),
    ("pagination", "Nomor halaman"), ("caption", "Keterangan tabel/gambar"), ("table", "Tabel"),
    ("numbering", "Penomoran"), ("equation", "Persamaan"), ("lists", "Daftar isi/tabel/gambar"),
    ("citation", "Sitasi"), ("bibliography", "Daftar pustaka"), ("abstract", "Abstrak"),
    ("cover", "Sampul / halaman judul"), ("approval", "Halaman pengesahan"),
]

DESCRIPTIONS: dict[str, str] = {
    "document.language": "Bahasa naskah utama.",
    "page.paper_size": "Ukuran kertas (A4, letter/kuarto, F4/folio).",
    "page.orientation": "Orientasi halaman.",
    "page.margin_top": "Margin atas.",
    "page.margin_bottom": "Margin bawah.",
    "page.margin_left": "Margin kiri (sisi jilid).",
    "page.margin_right": "Margin kanan.",
    "page.chapter_margin_top": ("Opsional: margin atas khusus halaman awal bab (mis. 5 cm), "
                                "bila berbeda dari margin atas."),
    "typography.font_family": "Jenis huruf isi. Times New Roman → TeX Gyre Termes; Arial/Helvetica → TeX Gyre Heros; "
                              "Palatino/Book Antiqua → TeX Gyre Pagella (klon metrik berlisensi bebas).",
    "typography.font_size": "Ukuran huruf isi naskah.",
    "typography.line_spacing": "Jarak baris isi dalam satuan 'spasi' Word (1,5 spasi → 1.5; 2 spasi → 2).",
    "paragraph.alignment": "Perataan paragraf isi: rata kiri-kanan (justify) atau rata kiri.",
    "paragraph.first_line_indent": "Indentasi baris pertama paragraf baru (mis. 1,25 cm).",
    "paragraph.indent_after_heading": "Apakah paragraf pertama setelah judul/subjudul juga menjorok.",
    "paragraph.space_after": "Jarak tambahan setelah paragraf (0 bila jarak antarparagraf = spasi biasa).",
    "heading.chapter.label_prefix": "Kata sebelum nomor bab, mis. 'BAB'.",
    "heading.chapter.number_style": "Gaya nomor bab: romawi besar (I, II) atau angka (1, 2).",
    "heading.chapter.alignment": "Perataan judul bab.",
    "heading.chapter.font_size": "Ukuran huruf judul bab.",
    "heading.chapter.uppercase": "Judul bab ditulis huruf kapital semua.",
    "heading.section.font_size": "Ukuran huruf subjudul tingkat 1 (mis. 1.1).",
    "heading.section.uppercase": "Subjudul tingkat 1 ditulis kapital semua.",
    "heading.section.number_format": ("Opsional: penomoran subjudul. decimal = 1.1 / 1.1.1; "
                                      "alpha_outline = A. / 1. / a. (nomor bab tidak ikut)."),
    "heading.subsection.font_size": "Opsional: ukuran huruf subjudul tingkat 2 (mis. 1.1.1); bila kosong sama dengan "
                                    "ukuran huruf isi.",
    "heading.numbering_depth": "Berapa tingkat subjudul yang bernomor (1.1 = 1, 1.1.1 = 2, 1.1.1.1 = 3; 0 = tanpa).",
    "heading.max_level": "Tingkat subjudul terdalam yang diizinkan (1–3).",
    "heading.appendix.label_prefix": "Kata sebelum nomor lampiran, mis. 'Lampiran'.",
    "heading.appendix.number_style": "Gaya nomor lampiran: angka (1, 2) atau huruf (A, B).",
    "heading.appendix.alignment": "Perataan judul lampiran.",
    "spacing.chapter_number_to_title": "Jarak (spasi) antara baris 'BAB I' dan judul bab.",
    "spacing.chapter_title_after": "Jarak (spasi) antara judul bab dan teks/subjudul pertama.",
    "spacing.section_before": "Jarak (spasi) sebelum subjudul tingkat 1.",
    "spacing.section_after": "Jarak (spasi) setelah subjudul tingkat 1.",
    "spacing.subsection_before": "Jarak (spasi) sebelum subjudul tingkat 2 ke bawah.",
    "spacing.subsection_after": "Jarak (spasi) setelah subjudul tingkat 2 ke bawah.",
    "spacing.heading_multiline": "Jarak baris di dalam judul/subjudul yang lebih dari satu baris.",
    "spacing.float_before": "Jarak (spasi) sebelum tabel/gambar.",
    "spacing.float_after": "Jarak (spasi) setelah tabel/gambar.",
    "spacing.caption_multiline": "Jarak baris keterangan tabel/gambar yang lebih dari satu baris.",
    "spacing.table_content": "Jarak baris isi tabel.",
    "spacing.abstract": "Jarak baris teks abstrak.",
    "spacing.toc": "Jarak baris daftar isi/tabel/gambar.",
    "spacing.toc_chapter_gap": "Jarak tambahan antarbab di daftar isi.",
    "spacing.quote": "Jarak baris kutipan langsung panjang (blok).",
    "spacing.bibliography": "Jarak baris di dalam satu entri daftar pustaka.",
    "spacing.bibliography_entry_gap": "Opsional: jarak antarsumber daftar pustaka (baris terakhir satu sumber ke baris "
                                      "pertama sumber berikutnya); bila kosong sama dengan jarak baris di dalam entri.",
    "pagination.front_matter_style": "Gaya nomor halaman bagian awal (sebelum Bab I): romawi kecil (i, ii), angka, "
                                     "atau tanpa nomor.",
    "pagination.front_matter_position": "Letak nomor halaman bagian awal.",
    "pagination.main_matter_style": "Gaya nomor halaman isi (Bab I dst.).",
    "pagination.main_matter_position": "Letak nomor halaman isi.",
    "pagination.chapter_page_position": "Opsional: letak nomor halaman khusus halaman awal bab dan halaman bertajuk "
                                        "(mis. tengah bawah), bila berbeda dari halaman isi lainnya.",
    "pagination.footer_distance": "Jarak nomor halaman dari tepi kertas.",
    "caption.figure.label": "Kata label gambar, mis. 'Gambar'.",
    "caption.figure.position": "Keterangan gambar di atas atau di bawah gambar.",
    "caption.table.label": "Kata label tabel, mis. 'Tabel'.",
    "caption.table.position": "Keterangan tabel di atas atau di bawah tabel.",
    "caption.label_separator": "Pemisah setelah nomor: titik dua ('Tabel 1.1:'), titik ('Tabel 1.1.'), spasi, en dash.",
    "caption.label_bold": "Label & nomor keterangan dicetak tebal.",
    "caption.single_line_center": "Keterangan satu baris dirata-tengahkan.",
    "caption.multiline_hang": "Baris lanjutan keterangan menjorok sejajar teks setelah nomor.",
    "table.note_font_size": "Ukuran huruf catatan/sumber di bawah tabel.",
    "caption.font_size": "Opsional: ukuran huruf keterangan gambar/tabel; bila kosong sama dengan ukuran huruf isi.",
    "numbering.float_scope": "Penomoran tabel/gambar per bab (2.1, 2.2) atau berurutan di seluruh naskah.",
    "equation.alignment": "Perataan persamaan matematika.",
    "equation.indent": "Indentasi persamaan bila rata kiri.",
    "equation.numbering_required": "Apakah semua persamaan wajib bernomor.",
    "lists.toc_title": "Judul halaman daftar isi, mis. 'DAFTAR ISI'.",
    "lists.lof_title": "Judul daftar gambar.",
    "lists.lot_title": "Judul daftar tabel.",
    "lists.lol_title": "Judul daftar lampiran.",
    "lists.page_column_header": "Tulisan di atas kolom nomor halaman pada daftar isi, mis. 'Halaman'.",
    "lists.toc_chapter_page_numbers": "Apakah baris judul bab di daftar isi diberi nomor halaman.",
    "citation.style": "Gaya sitasi: nama-tahun (authoryear), APA, angka ([1]), IEEE, atau catatan kaki (footnote: "
                      "rujukan lengkap pertama kali, berikutnya Ibid./Op. cit./Loc. cit.).",
    "citation.language": "Bahasa istilah sitasi (dkk. vs et al.).",
    "citation.parenthetical_conjunction": "Kata penghubung dua penulis di dalam kurung: and, &, atau bawaan.",
    "bibliography.title": "Judul daftar pustaka persis seperti di pedoman, mis. 'DAFTAR PUSTAKA'.",
    "bibliography.hanging_indent": "Indentasi gantung baris kedua dst. entri pustaka.",
    "abstract.max_words": "Jumlah kata maksimal abstrak.",
    "abstract.keywords_min": "Jumlah kata kunci minimal.",
    "abstract.keywords_max": "Jumlah kata kunci maksimal.",
    "cover.title_font_size": "Ukuran huruf judul di sampul/halaman judul.",
    "cover.title_top_space": "Jarak (spasi) judul sampul dari margin atas.",
    "cover.doctype_font_size": "Ukuran huruf jenis dokumen di sampul (mis. 'SKRIPSI', 'TUGAS AKHIR').",
    "cover.purpose_font_size": "Ukuran huruf kalimat tujuan ('Diajukan untuk memenuhi ...').",
    "cover.name_font_size": "Ukuran huruf nama & NPM di sampul.",
    "cover.footer_font_size": "Ukuran huruf blok institusi di bagian bawah sampul.",
    "cover.block_gap": "Jarak (spasi) antarblok di sampul.",
    "approval.heading_font_size": "Ukuran huruf judul halaman pengesahan.",
    "approval.title_font_size": "Ukuran huruf judul naskah di halaman pengesahan.",
    "approval.by_font_size": "Ukuran huruf 'Oleh' & identitas di halaman pengesahan.",
    "approval.identity_indent": "Indentasi blok identitas (Nama/NPM/Prodi) di halaman pengesahan.",
}

# Field metadata dokumen yang dapat dipakai sebagai placeholder {field} pada teks baku halaman sampul/pengesahan.
METADATA_FIELDS = [
    "title", "title_en", "author", "student_id", "birth_place_date", "degree", "study_program", "department",
    "faculty", "university", "city", "month", "year", "supervisors.0.name", "supervisors.0.nip",
    "supervisors.1.name", "supervisors.1.nip", "dean.name", "dean.nip", "program_coordinator.name",
    "program_coordinator.nip", "passed_date", "approved_date", "signed_date", "keywords_id", "keywords_en",
]


def rule_help() -> dict[str, Any]:
    """Kelompok, deskripsi, dan field placeholder untuk UI penyusunan template."""
    keys = list(registry()["rules"])
    group_names = dict(GROUPS)
    groups = [{"id": gid, "label": label, "keys": [k for k in keys if k.split(".")[0] == gid]}
              for gid, label in GROUPS if any(k.split(".")[0] == gid for k in keys)]
    other = [k for k in keys if k.split(".")[0] not in group_names]
    if other:
        groups.append({"id": "other", "label": "Lainnya", "keys": other})
    return {
        "groups": groups,
        "descriptions": {k: DESCRIPTIONS.get(k, "") for k in keys},
        "metadata_fields": METADATA_FIELDS,
    }
