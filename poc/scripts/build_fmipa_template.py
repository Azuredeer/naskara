"""Bangun template draft "Laporan TA (S1) penelitian empiris" dari Panduan TA/Tesis FMIPA USK 2024.

Setiap rule menyimpan provenance (halaman + kutipan) dari docs/04-pedoman-fmipa-2024.md.
Status semua rule: `extracted` (belum diverifikasi reviewer manusia, ADR-004), sehingga
template ini TIDAK dapat dipublikasikan sampai diverifikasi dan disetujui.

Keputusan sementara product owner (2026-12-04) untuk konflik K1–K13 dicatat di `source.note`.
Nilai yang sengaja menyimpang dari pedoman agar sesuai contoh TA FMIPA yang diterima (keputusan pemilik produk
7 Des 2026) dicatat di `source.override_reason` (elemen ke-5 tuple RULES); kutipan tetap teks pedoman.

Skrip ini satu-satunya sumber template FMIPA: ubah nilai di sini lalu jalankan ulang, jangan sunting JSON-nya.
Naikkan VERSION bila isi template berubah (dokumen lama memakai versi lama sampai di-upgrade).

Jalankan:  python scripts/build_fmipa_template.py
Output:    ../template-library/fakultas-matematika-dan-ilmu-pengetahuan-alam/laporan-ta-empiris.json
"""

import json
from pathlib import Path

from magister import add_magister

ROOT_SEED = Path(__file__).resolve().parents[2] / "apps" / "api" / "seed" / "fmipa-usk-2024" / "guideline.json"

OUT = Path(__file__).resolve().parents[2] / "template-library" / "fakultas-matematika-dan-ilmu-pengetahuan-alam" / "laporan-ta-empiris.json"
GUIDELINE = "FMIPA-USK-2024"
VERSION = "0.3.1"
FULL = "Fakultas Matematika dan Ilmu Pengetahuan Alam - Universitas Syiah Kuala"


def L(a, u):
    return {"amount": a, "unit": u}


# rule_key: (nilai, halaman, kutipan, catatan[, override_reason])
# Catatan "K#" = keputusan sementara product owner atas konflik/ambiguitas pedoman.
# Catatan "PILIHAN" = pedoman memberi rentang/tidak menyebut; nilai dipilih untuk draft.
RULES = {
    "document.language": ("indonesian", 61, "Bahasa Indonesia yang digunakan ... adalah bahasa tulis yang baku", None),
    "page.paper_size": ("A4", 50, "kertas putih berukuran A4 (210 x 297 mm) 80 gsm", None),
    "page.orientation": ("portrait", 55, "Tabel dapat ditempatkan membujur atau melintang", "Orientasi naskah tidak disebut eksplisit; tabel boleh melintang"),
    "page.margin_left": (L(3.5, "cm"), 50, "Margin kiri = 3,50 cm", None),
    "page.margin_top": (L(3, "cm"), 51, "Margin atas = 3,00 cm", None),
    "page.margin_right": (L(3, "cm"), 51, "Margin kanan = 3,00 cm", None),
    "page.margin_bottom": (L(3, "cm"), 51, "Margin bawah = 3,00 cm", None),
    "typography.font_family": ("TeX Gyre Termes", 50, "Times New Roman ukuran 12 poin", "K10: Times New Roman diganti klon metrik bebas lisensi TeX Gyre Termes"),
    "typography.font_size": (L(12, "pt"), 50, "Times New Roman ukuran 12 poin", None),
    "typography.line_spacing": (1.3, 51, "Seluruh Bagian Isi diketik dengan jarak 1,5 spasi", None,
                                 "Disesuaikan dengan contoh TA FMIPA yang diterima (jarak baris ±18 pt; keputusan pemilik produk 7 Des 2026). Pedoman 2024 menyebut 1,5 spasi."),
    "paragraph.alignment": ("justify", 53, "Pengetikan dalam suatu paragraf harus rata kiri-kanan (justify)", None),
    "paragraph.first_line_indent": (L(1.25, "cm"), 53, "Paragraf baru dimulai dengan jarak 1,25 cm dari margin kiri", None),
    "paragraph.indent_after_heading": (True, 53, "Paragraf baru dimulai dengan jarak 1,25 cm dari margin kiri", "Tidak ada pengecualian paragraf pertama"),
    "paragraph.space_after": (L(0, "pt"), 53, "Jarak antara baris terakhir suatu paragraf dan paragraf berikutnya adalah sama 1,5 spasi", None),
    "heading.chapter.label_prefix": ("BAB", 41, "BAB I PENDAHULUAN", None),
    "heading.chapter.number_style": ("roman_upper", 41, "BAB I ... BAB V", None),
    "heading.chapter.alignment": ("center", 1, "(contoh tata letak BAB I di panduan)", "K4: tidak disebut; mengikuti contoh panduan"),
    "heading.chapter.font_size": (L(14, "pt"), 52, "Judul bab diketik dengan huruf Times New Roman ukuran 14 poin, kapital dan ditebalkan", "K8: 14 pt"),
    "heading.chapter.uppercase": (True, 52, "ukuran 14 poin, kapital dan ditebalkan", None),
    "heading.section.font_size": (L(12, "pt"), 52, "Subjudul diketik dengan huruf Times New Roman ukuran 12 poin, kapital dan ditebalkan", None),
    "heading.section.uppercase": (True, 52, "ukuran 12 poin, kapital dan ditebalkan", None),
    "heading.numbering_depth": (3, 52, "nomor bab ... nomor urut subjudul ... nomor urut subsubjudul", None),
    "heading.max_level": (2, 52, "Subjudul ... Subsubjudul", "Tidak ada tingkat judul keempat"),
    "heading.appendix.label_prefix": ("Lampiran", 50, "Contoh: Lampiran 1. <Judul Lampiran>", None),
    "heading.appendix.number_style": ("arabic", 47, "diberi nomor urut dengan angka Arab (Lampiran 1, Lampiran 2, dst)", None),
    "heading.appendix.alignment": ("left", 47, "Judul Lampiran ditulis di sudut kiri atas", None),
    "spacing.chapter_number_to_title": (1, 52, "Nomor bab dan judul bab berjarak satu spasi", None),
    "spacing.chapter_title_after": (2.6, 52, "Judul bab dengan baris pertama atau subjudul berjarak 3 x 1,5 spasi", None,
                                    "Disesuaikan dengan contoh TA FMIPA yang diterima: judul bab/subjudul berjarak satu baris kosong (±36 pt, = 2 x spasi 1,3; keputusan pemilik produk 7 Des 2026). Pedoman 2024 menyebut 3 x 1,5 spasi."),
    "spacing.section_before": (2.6, 52, "Jarak antara baris terakhir suatu paragraf dengan subjudul baru adalah tiga spasi", None,
                               "Disesuaikan dengan contoh TA FMIPA yang diterima: judul bab/subjudul berjarak satu baris kosong (±36 pt, = 2 x spasi 1,3; keputusan pemilik produk 7 Des 2026). Pedoman 2024 menyebut 3 spasi."),
    "spacing.section_after": (1.5, 52, "Jarak baris terakhir subjudul dengan paragraf di bawahnya adalah 1,5 spasi", None),
    "spacing.subsection_before": (1.5, 52, "Jarak antara baris terakhir suatu paragraf dengan subsubjudul baru adalah 1,5 spasi", None),
    "spacing.subsection_after": (1.5, 52, "Jarak baris terakhir subsubjudul dengan paragraf di bawahnya adalah 1,5 spasi", None),
    "spacing.heading_multiline": (1, 52, "Bila subjudul lebih dari satu baris, maka baris berikutnya berjarak satu spasi", None),
    "spacing.float_before": (3, 56, "Jarak paragraf terakhir teks yang mendahului judul tabel adalah tiga spasi", None),
    "spacing.float_after": (3, 56, "Jarak baris terakhir suatu tabel dengan paragraf teks di bawahnya juga tiga spasi", None),
    "spacing.caption_multiline": (1, 51, "Judul tabel atau keterangan gambar yang terdiri lebih dari satu baris (1 spasi)", None),
    "spacing.table_content": (1, 51, "Isi tabel atau isi Lampiran (bervariasi antara 1-1,5 spasi)", "K12 PILIHAN: 1 spasi dari rentang 1–1,5"),
    "spacing.abstract": (1, 51, "Abstrak dalam bahasa Indonesia dan Inggris (1 spasi)", None),
    "spacing.toc": (1, 51, "Daftar isi (1 spasi), kecuali jarak antar bab (2 spasi)", None),
    "spacing.toc_chapter_gap": (2, 51, "Daftar isi (1 spasi), kecuali jarak antar bab (2 spasi)", None),
    "spacing.quote": (1, 53, "Jika kutipan panjangnya lebih dari 5 baris, maka seluruh kutipan diketik satu spasi", None),
    "spacing.bibliography": (1, 51, "Sumber bacaan pada Daftar Kepustakaan (1 spasi)", None),
    "pagination.front_matter_style": ("roman_lower", 51, "menggunakan angka Romawi kecil (i, ii, iii dst.)", None),
    "pagination.front_matter_position": ("bottom_center", 51, "Nomor-nomor halaman bagian Pembuka ini ditempatkan di bagian tengah bawah", None),
    "pagination.main_matter_style": ("arabic", 51, "Seluruh Bagian Isi dan Bagian Penutup diberi nomor halaman yang menggunakan angka Arab", None),
    "pagination.main_matter_position": ("bottom_right", 51, "Nomor-nomor halaman ini ditempatkan di bagian kanan bawah", None),
    "pagination.footer_distance": (L(2, "cm"), 51, "dengan footer 2,0 cm", None),
    "caption.figure.label": ("Gambar", 56, "Gambar 2.3. Morfologi tungkai belakang kelulut", None),
    "caption.figure.position": ("below", 56, "Judul gambar beserta keterangannya ditempatkan 1,5 spasi di bawah gambar", None),
    "caption.table.label": ("Tabel", 54, "Tabel 2.1. Desain dan analisis ...", None),
    "caption.table.position": ("above", 54, "Judul tabel ditempatkan di atas tabel", None),
    "caption.label_separator": ("period", 54, "nomor urut tabel yang diakhiri dengan tanda baca titik", None),
    "caption.label_bold": (False, 54, "tidak dicetak tebal", "Diterapkan juga pada label (contoh panduan tidak menebalkan label)"),
    "caption.single_line_center": (True, 54, "judul tabel yang hanya memiliki satu baris diketik rata tengah (center)", None),
    "caption.multiline_hang": (True, 54, "baris berikutnya diketik berjarak 1 (satu) spasi dan dimulai di bawah huruf awal judul tabel", None),
    "table.note_font_size": (L(10, "pt"), 56, "Sumber dan keterangan lain ... Times New Roman ukuran 10 point", None),
    "numbering.float_scope": ("per_chapter", 47, "tabel pertama di Bab II diberi penomoran Tabel 2.1", None),
    "equation.alignment": ("left", 58, "Semua persamaan matematika ditulis dengan tabulasi 1,5 cm dari kiri", None),
    "equation.indent": (L(1.5, "cm"), 58, "tabulasi 1,5 cm dari kiri", None),
    "equation.numbering_required": (True, 58, "harus mempunyai nomor yang diletakkan di sebelahnya dan rata kanan", None),
    "lists.toc_title": ("DAFTAR ISI", 108, "Lampiran 13. Format Daftar Isi — DAFTAR ISI", None),
    "lists.lof_title": ("DAFTAR GAMBAR", 108, "Daftar Gambar", None),
    "lists.lot_title": ("DAFTAR TABEL", 108, "Daftar Tabel", None),
    "lists.lol_title": ("DAFTAR LAMPIRAN", 108, "Daftar Lampiran", None),
    "lists.page_column_header": ("Halaman", 108, "DAFTAR ISI / Halaman", None),
    "lists.toc_chapter_page_numbers": (False, 108, "BAB I PENDAHULUAN (tanpa nomor halaman pada contoh)", "Mengikuti contoh Lampiran 13"),
    "citation.style": ("apa", 59, "Penulisan Daftar Kepustakaan mengacu pada APA (American Psychological Association) style", "K5: APA 7 (biblatex-apa)"),
    "citation.language": ("english", 53, "Kim and Lee (2002) ... Miller et al. (2002)", "K5: istilah sitasi mengikuti contoh (and, et al.)"),
    "citation.parenthetical_conjunction": ("and", 54, "(Kim and Lee, 2002)", "K5: 'and' di dalam kurung sesuai contoh, bukan '&' APA 7"),
    "bibliography.title": ("DAFTAR PUSTAKA", 108, "DAFTAR KEPUSTAKAAN", None,
                           "Mengikuti contoh TA FMIPA yang diterima (keputusan pemilik produk 7 Des 2026). Pedoman 2024 menulis 'DAFTAR KEPUSTAKAAN'."),
    "bibliography.hanging_indent": (L(1.25, "cm"), 51, "dengan indentation 1,25 cm pada baris kedua dan seterusnya", None),
    "abstract.max_words": (250, 46, "maksimum 250 kata yang diketik berjarak satu spasi", None),
    "abstract.keywords_min": (4, 105, "Kata kunci terdiri dari 4-6 kata", None),
    "abstract.keywords_max": (6, 105, "Kata kunci terdiri dari 4-6 kata", None),
    "cover.title_font_size": (L(18, "pt"), 101, "JUDUL (Times New Roman 18-20 pt, center, bold, capital", "K12 PILIHAN: 18 pt dari rentang 18–20"),
    "cover.title_top_space": (4, 101, "4 spasi dari margin atas halaman", None),
    "cover.doctype_font_size": (L(16, "pt"), 101, "(Times New Roman 16 pt, center, bold, capital, 3 spasi setelah baris terakhir Judul", None),
    "cover.purpose_font_size": (L(12, "pt"), 101, "(Times New Roman 12 pt, center, 3 spasi setelah", None),
    "cover.name_font_size": (L(14, "pt"), 101, "(Times New Roman 14 pt, center, bold, capital, underlined", None),
    "cover.footer_font_size": (L(14, "pt"), 101, "(Times New Roman 14 pt, center, bold, capital, baris terakhir margin bawah halaman)", None),
    "cover.block_gap": (3, 101, "3 spasi setelah ...", None),
    "approval.heading_font_size": (L(16, "pt"), 102, "PENGESAHAN (Times New Roman 16 pt, center, bold, capital", None),
    "approval.title_font_size": (L(16, "pt"), 102, "JUDUL (Times New Roman 16-18 pt", "K12 PILIHAN: 16 pt dari rentang 16–18"),
    "approval.by_font_size": (L(14, "pt"), 102, "Oleh (Times New Roman 14 pt", None),
    "approval.identity_indent": (L(3.5, "cm"), 102, "(Times New Roman 12 pt, indent 3,5 cm", None),
}

STRUCTURE = [
    {"key": "title_page", "kind": "generated", "source": "title_page", "required": True,
     "toc_title": "Halaman Judul", "hide_page_number": True,
     "requires_metadata": ["title", "author", "student_id", "degree", "study_program", "department", "month", "year"],
     "params": {
         "doc_type": "TUGAS AKHIR",
         "purpose": "Diajukan untuk melengkapi tugas-tugas dan\nmemenuhi syarat-syarat guna memperoleh gelar {degree}",
         "by_label": "Oleh:",
         "logo_asset": "usk-logo",
         "institution_lines": ["Program Studi {study_program} Departemen {department}",
                               "Fakultas Matematika dan Ilmu Pengetahuan Alam",
                               "Universitas Syiah Kuala, Banda Aceh",
                               "{month}, {year}"]},
     "source_ref": {"page": 101, "quote": "Lampiran 7. Format Sampul dan Halaman Judul"}},
    {"key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
     "toc_title": "Halaman Pengesahan", "hide_page_number": True,
     "requires_metadata": ["title", "title_en", "author", "student_id", "study_program",
                           "supervisors.0.name", "dean.name", "program_coordinator.name"],
     "params": {
         "heading": "PENGESAHAN", "by_label": "Oleh",
         "identity": ["Nama|{author}", "NPM|{student_id}", "Program Studi|{study_program}"],
         "approve_label": "Menyetujui:",
         "signatures_1": ["Pembimbing I,|{supervisors.0.name}|NIP. {supervisors.0.nip}",
                          "Pembimbing II,|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
         "acknowledge_label": "Mengetahui:",
         "signatures_2": ["Dekan FMIPA\nUniversitas Syiah Kuala,|{dean.name}|NIP. {dean.nip}",
                          "Koordinator Program Studi {study_program} FMIPA\nUniversitas Syiah Kuala,|{program_coordinator.name}|NIP. {program_coordinator.nip}"],
         "footer": ["Lulus Sidang Sarjana pada hari {passed_date}", "Tugas Akhir disahkan pada hari {approved_date}"]},
     "source_ref": {"page": 102, "quote": "Lampiran 8. Format Halaman Pengesahan"}},
    {"key": "plagiarism_statement", "kind": "generated", "source": "statement", "required": True,
     "title": "PERNYATAAN BEBAS PLAGIASI", "toc_title": "Pernyataan Bebas Plagiasi",
     "requires_metadata": ["author", "birth_place_date", "student_id", "study_program", "faculty", "title"],
     "params": {
         "intro": "Saya yang bertanda tangan di bawah ini,",
         "identity": ["Nama lengkap|{author}", "Tempat/tanggal lahir|{birth_place_date}", "NPM|{student_id}",
                      "Program Studi|{study_program}", "Fakultas|{faculty}", "Judul Tugas Akhir|{title}"],
         "paragraphs": [
             "Menyatakan dengan sesungguhnya bahwa Laporan Tugas Akhir saya dengan judul di atas adalah hasil karya saya sendiri bersama dosen pembimbing dan bebas plagiasi.",
             "Jika ternyata di kemudian hari terbukti bahwa Laporan Tugas Akhir merupakan hasil plagiasi, saya bersedia menerima sanksi yang berlaku di Universitas Syiah Kuala."],
         "place_date": "Banda Aceh, {signed_date}", "closing_label": "Yang menyatakan,",
         "signer_name": "{author}", "signer_id": "NPM. {student_id}", "identity_line_spacing": "body"},
     "source_ref": {"page": 103, "quote": "Lampiran 9. Pernyataan Bebas Plagiasi"}},
    {"key": "publication_statement", "kind": "generated", "source": "statement", "required": True,
     "title": "PERNYATAAN PERSETUJUAN PUBLIKASI DAN EMBARGO KARYA TULIS CIVITAS AKADEMIKA USK",
     "toc_title": "Pernyataan Persetujuan Publikasi",
     "requires_metadata": ["author", "student_id", "title", "faculty", "department", "study_program",
                           "supervisors.0.name", "program_coordinator.name"],
     "params": {
         "intro": "Saya yang bertanda tangan di bawah ini:",
         "identity": ["Nama|{author}", "NPM|{student_id}", "Judul|{title}", "Fakultas|{faculty}",
                      "Departemen|{department}", "Program Studi|{study_program}"],
         "paragraphs": [
             "menyetujui:",
             "( ) untuk mengunggah softcopy Tugas Akhir saya di atas secara penuh atau full-text di Repository Perpustakaan USK dan diakses atau terbaca lewat mesin pencari internet secara publik;",
             "( ) untuk mengunggah softcopy Tugas Akhir saya di atas secara parsial atau hanya bagian tertentu (misalnya Cover, Lembar Pengesahan, Abstrak, Daftar Isi, Pendahuluan dan Kesimpulan) ke Repository Perpustakaan USK dan diakses atau terbaca lewat mesin pencari internet secara publik;",
             "( ) untuk tidak membolehkan sama sekali bagian Tugas Akhir diakses online sampai dengan .......... (tulis tanggal, bulan, tahun; atau selamanya/tidak terhingga) dengan alasan: ..........",
             "dan setuju memberikan atau mengunggah softcopy Tugas Akhir kepada Perpustakaan USK secara penuh dalam bentuk PDF untuk disimpan secara private ke dalam Repository yang tidak bisa dijangkau oleh mesin pencari (mis. Google). Demikian pernyataan ini dibuat untuk dipergunakan sebagaimana mestinya."],
         "place_date": "Banda Aceh, {signed_date}", "closing_label": "Yang menyatakan,",
         "signer_name": "{author}", "signer_id": "",
         "acknowledge_label": "Mengetahui,",
         "signatures": ["Pembimbing|{supervisors.0.name}|NIP. {supervisors.0.nip}",
                        "Koordinator Program Studi|{program_coordinator.name}|NIP. {program_coordinator.nip}"],
         "note": "* Centang ( ) salah satu", "paragraph_gap": "0.3", "line_spacing": "1", "compact": "1"}},
    {"key": "declaration", "kind": "editable", "render_as": "unnumbered_chapter", "title": "DEKLARASI",
     "title_locked": True, "toc_title": None, "required": False, "min": 0, "max": 1,
     "source_ref": {"page": 104, "quote": "Halaman Deklarasi dicantumkan untuk penelitian ... bagian dari hibah penelitian dosen"}},
    {"key": "abstract_id", "kind": "editable", "render_as": "abstract", "title": "ABSTRAK", "title_locked": True,
     "toc_title": "Abstrak", "required": True, "min": 1, "max": 1,
     "requires_metadata": ["keywords_id"],
     "params": {"keywords_field": "keywords_id", "keywords_label": "Kata kunci:", "keywords_label_style": "bold"},
     "source_ref": {"page": 105, "quote": "Lampiran 11a. Format Abstrak"}},
    {"key": "abstract_en", "kind": "editable", "render_as": "abstract", "title": "ABSTRACT", "title_locked": True,
     "toc_title": "Abstract", "required": True, "min": 1, "max": 1,
     "requires_metadata": ["keywords_en"],
     "params": {"keywords_field": "keywords_en", "keywords_label": "Keywords:", "keywords_label_style": "bold"},
     "source_ref": {"page": 106, "quote": "Lampiran 11b. Format Abstract (K2: halaman terpisah)"}},
    {"key": "foreword", "kind": "editable", "render_as": "unnumbered_chapter", "title": "KATA PENGANTAR",
     "title_locked": True, "toc_title": "Kata Pengantar", "required": True, "min": 1, "max": 1,
     "source_ref": {"page": 107, "quote": "Lampiran 12. Contoh Kata Pengantar (K1: setelah Abstrak)"}},
    {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "Daftar Isi"},
    {"key": "lot", "kind": "generated", "source": "list_of_tables", "toc_title": "Daftar Tabel", "min_items": 3,
     "source_ref": {"page": 47, "quote": "tidak selalu diperlukan kecuali bila naskah memiliki lebih dari dua tabel/gambar"}},
    {"key": "lof", "kind": "generated", "source": "list_of_figures", "toc_title": "Daftar Gambar", "min_items": 3,
     "source_ref": {"page": 47, "quote": "tidak selalu diperlukan kecuali bila naskah memiliki lebih dari dua tabel/gambar"}},
    {"key": "loa", "kind": "generated", "source": "list_of_appendices", "toc_title": "Daftar Lampiran", "min_items": 1},
    {"key": "chapter_1", "kind": "editable", "render_as": "chapter", "title": "PENDAHULUAN", "title_locked": True,
     "required": True, "min": 1, "max": 1,
     "default_headings": ["Latar Belakang", "Rumusan Masalah", "Tujuan Penelitian", "Hipotesis", "Manfaat Penelitian"],
     "source_ref": {"page": 41, "quote": "BAB I PENDAHULUAN 1.1 Latar Belakang ... 1.5. Manfaat Penelitian"}},
    {"key": "chapter_2", "kind": "editable", "render_as": "chapter", "title": "TINJAUAN PUSTAKA", "title_locked": True,
     "required": True, "min": 1, "max": 1, "source_ref": {"page": 41, "quote": "BAB II TINJAUAN KEPUSTAKAAN"}},
    {"key": "chapter_3", "kind": "editable", "render_as": "chapter", "title": "METODE PENELITIAN", "title_locked": True,
     "required": True, "min": 1, "max": 1,
     "default_headings": ["Tempat dan Waktu Penelitian", "Alat dan Bahan", "Prosedur Penelitian"],
     "source_ref": {"page": 41, "quote": "BAB III METODE PENELITIAN 3.1. Tempat dan Waktu Penelitian ... (jadwal & biaya khusus proposal, hlm. 49)"}},
    {"key": "chapter_4", "kind": "editable", "render_as": "chapter", "title": "HASIL DAN PEMBAHASAN", "title_locked": True,
     "required": True, "min": 1, "max": 1, "source_ref": {"page": 41, "quote": "BAB IV HASIL DAN PEMBAHASAN"}},
    {"key": "chapter_5", "kind": "editable", "render_as": "chapter", "title": "KESIMPULAN DAN SARAN", "title_locked": True,
     "required": True, "min": 1, "max": 1, "default_headings": ["Kesimpulan", "Saran"],
     "source_ref": {"page": 41, "quote": "BAB V KESIMPULAN DAN SARAN"}},
    {"key": "bibliography", "kind": "generated", "source": "bibliography", "required": True, "toc_title": "DAFTAR PUSTAKA"},
    {"key": "glossary", "kind": "editable", "render_as": "unnumbered_chapter", "title": "DAFTAR ISTILAH", "title_locked": True,
     "toc_title": "DAFTAR ISTILAH", "required": False, "min": 0, "max": 1,
     "source_ref": {"page": 41, "quote": "Daftar Istilah (jika ada) (K7)"}},
    {"key": "appendix", "kind": "editable", "render_as": "appendix", "toc_title": "LAMPIRAN", "repeatable": True,
     "min": 0, "max": None, "source_ref": {"page": 50, "quote": "Lampiran-Lampiran ditempatkan setelah Daftar Kepustakaan"}},
    {"key": "biodata", "kind": "editable", "render_as": "unnumbered_chapter", "title": "BIODATA", "title_locked": True,
     "toc_title": None, "required": True, "min": 1, "max": 1,
     "source_ref": {"page": 50, "quote": "Biodata ... dibutuhkan hanya untuk Laporan Tugas Akhir ... diletakkan pada halaman paling akhir"}},
]


def build() -> dict:
    rules = {}
    for i, (key, (value, page, quote, note, *override)) in enumerate(sorted(RULES.items()), start=1):
        source = {"guideline_rule_id": f"{GUIDELINE}-R{i:03d}", "page": page, "quote": quote,
                  "inherited_from": None, "note": note}
        if override:
            source["override_reason"] = override[0]
        rules[key] = {"value": value, "status": "extracted", "source": source}
    return {
        "schema_version": "1.0.0",
        "template": {
            "code": "FMIPA-USK-2024-TA-EMPIRIS",
            "name": f"Template Tugas Akhir - {FULL}",
            "university": "Universitas Syiah Kuala",
            "faculty": "Fakultas Matematika dan Ilmu Pengetahuan Alam",
            "study_program": None,
            "document_type": "undergraduate_thesis",
            "variant": "empirical",
            "version": VERSION,
            "status": "draft",
            "is_dummy": False,
            "layout_pack": {"name": "basic", "version": "0.2.0"},
            "guideline": {"id": GUIDELINE, "title": FULL,
                          "issued": "2024-10-31", "scope": "faculty"},
        },
        "rules": rules,
        "structure": STRUCTURE,
    }


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{OUT} ({len(RULES)} rules, {len(STRUCTURE)} structure items)")

    # Template Magister (Tesis) di folder yang sama
    add_magister(OUT, ROOT_SEED, issue_code="K14", official=True, pages=[55], official_note='Lihat 5.1.1: "Laporan TA/Tesis melalui penelitian empiris memiliki sistematika penulisan".')
