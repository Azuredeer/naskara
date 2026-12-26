"""Bangun template draf Skripsi & Proposal Skripsi dari Panduan Penulisan Tugas Akhir FKP USK 2024.

Sumber: PANDUAN-PENULISAN-TUGAS-AKHIR-FKP-USK.pdf (Keputusan Rektor USK No. 4126/UN11/KPT/2024, 35 hlm.),
diunggah admin ke pedoman FKP-USK. Nomor halaman = halaman FISIK PDF (halaman tercetak + 6), sehingga penampil
PDF di menu Pedoman langsung membuka halaman yang benar. Kutipan disalin persis dari teks PDF agar lulus
pemeriksaan kutipan otomatis.

Status semua aturan: `extracted` (belum diverifikasi approver, ADR-004): template TIDAK dapat diterbitkan sampai
setiap aturan disetujui. Nilai yang tidak diatur tegas oleh pedoman diberi catatan "ISU FKP-I#" dan dicatat
sebagai isu pedoman (apps/api/seed/fkp-usk-2024/guideline.json) untuk diputuskan pemilik pedoman.

Jalankan:  python poc/scripts/build_fkp_template.py
Output:    template-library/fakultas-kelautan-dan-perikanan/{skripsi,proposal-skripsi}.json
            (satu template fakultas per jenis dokumen: keempat prodi FKP memakai pedoman yang sama, sehingga nama
            prodi diambil dari data dokumen)

Buku Panduan Penulisan Skripsi Prodi Budidaya Perairan (Juni 2023, 25 hlm.) lebih lama dari pedoman ini dan
berbeda di beberapa aturan; template tetap mengikuti pedoman 2024, perbedaannya dicatat sebagai isu FKP-I6.
"""

import json
from pathlib import Path

from magister import add_magister

LIB = Path(__file__).resolve().parents[2] / "template-library" / "fakultas-kelautan-dan-perikanan"
GUIDELINE = "FKP-USK"
FACULTY = "Fakultas Kelautan dan Perikanan"
FULL = f"{FACULTY} - Universitas Syiah Kuala"


def L(a, u):
    return {"amount": a, "unit": u}


# Kutipan yang dipakai berulang (halaman fisik PDF)
P17_SPASI = "Jarak antara 2 baris pada bagian inti penulisan dibuat 1. 5 spasi"
P17_BAB = "Judul bab diketik dengan huruf KAPITAL, tebal, Times New Roman, font 14, center"
P17_PARAGRAF = "Paragraf baru dimulai dari batas tepi kiri penulisan"
P33_TOC = "DAFTAR ISI Halaman PENGESAHAN"
P13_NOMOR = "Tabel dan gambar diberi nomor Arab dan menyesuaikan dengan Bab, diakhir tanpa titik"

# rule_key: (nilai, halaman PDF, kutipan, catatan). Catatan "ISU FKP-I#" = tidak diatur tegas; nilai usulan.
RULES = {
    "document.language": ("indonesian", 18, "kata baku yang merujuk pada kamus besar bahasa indonesia (KBBI)", None),
    "page.paper_size": ("A4", 17, "Ukuran kertas A4 (21 cm x 29,7 cm)", None),
    "page.orientation": ("portrait", 17, "Ukuran kertas A4 (21 cm x 29,7 cm)", "Lebar 21 cm × tinggi 29,7 cm = potret"),
    "page.margin_top": (L(3, "cm"), 17, "tepi atas: 3 cm", None),
    "page.margin_bottom": (L(2.5, "cm"), 17, "tepi bawah 2,5 cm", None),
    "page.margin_left": (L(4, "cm"), 17, "tepi kiri 4 cm", None),
    "page.margin_right": (L(2.5, "cm"), 17, "tepi kanan 2,5 cm", None),
    "typography.font_family": ("TeX Gyre Termes", 17, "Huruf yang digunakan adalah font Times New Roman",
                               "Times New Roman diganti klon metrik bebas lisensi TeX Gyre Termes (ukuran huruf identik)"),
    "typography.font_size": (L(12, "pt"), 17, "font Times New Roman, ukuran 12", None),
    "typography.line_spacing": (1.5, 17, P17_SPASI, None),
    "paragraph.alignment": ("justify", 17, "rata kiri kanan (justify)", None),
    "paragraph.first_line_indent": (L(0, "cm"), 17, P17_PARAGRAF, "Paragraf tanpa indentasi baris pertama"),
    "paragraph.indent_after_heading": (False, 17, P17_PARAGRAF, "Paragraf setelah judul juga tanpa indentasi"),
    "paragraph.space_after": (L(6, "pt"), 17, "Antar paragraf diberi spasi 6 pt", None),
    "heading.chapter.label_prefix": ("BAB", 33, "BAB I PENDAHULUAN", None),
    "heading.chapter.number_style": ("roman_upper", 33, "BAB I PENDAHULUAN", "Contoh Daftar Isi naskah: BAB I … BAB V"),
    "heading.chapter.alignment": ("center", 17, P17_BAB, None),
    "heading.chapter.font_size": (L(14, "pt"), 17, P17_BAB, None),
    "heading.chapter.uppercase": (True, 17, P17_BAB, None),
    "heading.section.font_size": (L(12, "pt"), 17, "Sub Bab diketik mulai dari batas kiri, Times New Roman, font 12, bold", None),
    "heading.section.uppercase": (False, 17, "Semua kata dimulai dengan huruf besar kecuali data penghubung",
                                  "Sub bab ditulis Huruf Awal Kapital, bukan seluruhnya kapital"),
    "heading.numbering_depth": (2, 17, "Sub-sub bab dimulai dari batas kiri", "Sub bab (1.1) dan sub-sub bab (1.1.1) bernomor"),
    "heading.max_level": (2, 17, "Sub-sub bab dimulai dari batas kiri", None),
    "heading.appendix.label_prefix": ("Lampiran", 30, "Lampiran 3 Halaman abstrak", None),
    "heading.appendix.number_style": ("arabic", 30, "Lampiran 3 Halaman abstrak", None),
    "heading.appendix.alignment": ("left", 30, "Lampiran 3 Halaman abstrak", "ISU FKP-I1: perataan judul lampiran tidak disebut; contoh lampiran rata kiri"),
    "spacing.chapter_number_to_title": (2, 17, "Jarak antara bab dan judul bab 2 spasi", None),
    "spacing.chapter_title_after": (4, 17, "Jarak antara judul bab dengan sub bab 4 spasi", None),
    "spacing.section_before": (4, 17, "Jarak antar sub bab 4 spasi", None),
    "spacing.section_after": (1.5, 17, P17_SPASI, "ISU FKP-I1: jarak setelah sub bab tidak disebut; usulan = jarak baris isi"),
    "spacing.subsection_before": (1.5, 17, P17_SPASI, "ISU FKP-I1: jarak sub-sub bab tidak disebut; usulan = jarak baris isi"),
    "spacing.subsection_after": (1.5, 17, P17_SPASI, "ISU FKP-I1: jarak sub-sub bab tidak disebut; usulan = jarak baris isi"),
    "spacing.heading_multiline": (1, 17, P17_BAB, "ISU FKP-I1: judul lebih dari satu baris tidak diatur; usulan 1 spasi"),
    "spacing.float_before": (1.5, 13, "Tabel disajikan tanpa menggunakan garis vertikal", "ISU FKP-I1: jarak sebelum tabel/gambar tidak disebut; usulan = jarak baris isi"),
    "spacing.float_after": (1.5, 13, "Tabel disajikan tanpa menggunakan garis vertikal", "ISU FKP-I1: jarak sesudah tabel/gambar tidak disebut; usulan = jarak baris isi"),
    "spacing.caption_multiline": (1, 13, P13_NOMOR, "ISU FKP-I1: keterangan dua baris pada contoh berjarak satu spasi"),
    "spacing.table_content": (1, 13, "Tabel disajikan tanpa menggunakan garis vertikal", "ISU FKP-I1: isi tabel pada contoh berjarak satu spasi"),
    "spacing.abstract": (1, 10, "ditulis dalam satu spasi, disusun dalam satu paragraf", None),
    "spacing.toc": (1, 11, "Daftar isi ditulis dalam spasi 1", None),
    "spacing.toc_chapter_gap": (0, 33, P33_TOC, "Contoh Daftar Isi tanpa baris kosong antarbab"),
    "spacing.quote": (1, 18, "Penulisan nama dalam naskah ditulis nama akhir", "ISU FKP-I1: kutipan langsung panjang tidak diatur; usulan 1 spasi"),
    "spacing.bibliography": (1, 15, "Daftar pustaka ditulis dalam spasi 1", None),
    "pagination.front_matter_style": ("roman_lower", 19, "menggunakan angka romawi kecil (i, ii, iii, iv)", None),
    "pagination.front_matter_position": ("bottom_center", 19, "Nomor halaman ditempatkan di tengah bagian bawah", None),
    "pagination.main_matter_style": ("arabic", 19, "menggunakan angka latin (1,2,3, dan seterusnya)", None),
    "pagination.main_matter_position": ("bottom_center", 19, "Nomor halaman ditempatkan di tengah bagian bawah", None),
    "pagination.footer_distance": (L(1.5, "cm"), 19, "Nomor halaman diketik dengan jarak 1,5 cm dari tepi bawah", None),
    "caption.figure.label": ("Gambar", 14, "Gambar 4.1 Rata-rata nilai logam Cadmium (Cd)", None),
    "caption.figure.position": ("below", 14, "Gambar 4.1 Rata-rata nilai logam Cadmium (Cd)", "Contoh: keterangan di bawah gambar"),
    "caption.table.label": ("Tabel", 13, "Tabel 4.1 → Artinya tabel pertama pada bab 4", None),
    "caption.table.position": ("above", 13, "Tabel 4.1 Rerata pertumbuhan dan kelangsungan hidup larva", "Contoh: judul di atas tabel"),
    "caption.label_separator": ("space", 13, P13_NOMOR, "\"Tabel 4.1 Rerata …\": nomor diikuti spasi, tanpa titik"),
    "caption.label_bold": (False, 13, "Tabel 4.1 Rerata pertumbuhan dan kelangsungan hidup larva", "ISU FKP-I1: huruf tebal label tidak disebut; contoh tidak tebal"),
    "caption.single_line_center": (True, 13, "Posisi gambar dan keterangan simetris di tenga", None),
    "caption.multiline_hang": (False, 13, "Tabel 4.1 Rerata pertumbuhan dan kelangsungan hidup larva",
                               "Contoh: baris kedua keterangan tabel dirata-tengah, tidak menjorok"),
    "table.note_font_size": (L(10, "pt"), 13, "Tabel disajikan tanpa menggunakan garis vertikal", "ISU FKP-I1: ukuran huruf catatan tabel tidak disebut; usulan 10 pt"),
    "numbering.float_scope": ("per_chapter", 13, P13_NOMOR, None),
    "equation.alignment": ("center", 17, "rata kiri kanan (justify)", "ISU FKP-I2: penulisan persamaan tidak diatur pedoman FKP; usulan persamaan di tengah"),
    "equation.indent": (L(0, "cm"), 17, "rata kiri kanan (justify)", "ISU FKP-I2: tidak diatur; usulan tanpa indentasi"),
    "equation.numbering_required": (True, 13, P13_NOMOR, "ISU FKP-I2: tidak diatur; usulan diberi nomor per bab seperti tabel/gambar"),
    "lists.toc_title": ("DAFTAR ISI", 33, P33_TOC, None),
    "lists.lof_title": ("DAFTAR GAMBAR", 33, "DAFTAR GAMBAR", None),
    "lists.lot_title": ("DAFTAR TABEL", 33, "DAFTAR TABEL", None),
    "lists.lol_title": ("DAFTAR LAMPIRAN", 33, "DAFTAR LAMPIRAN", None),
    "lists.page_column_header": ("Halaman", 33, P33_TOC, None),
    "lists.toc_chapter_page_numbers": (True, 33, "BAB I PENDAHULUAN", "Contoh: baris BAB diberi nomor halaman"),
    "citation.style": ("authoryear", 18, "Penulisan nama dalam naskah ditulis nama akhir atau nama keluarga/marga", None),
    "citation.language": ("indonesian", 18, "(Zulfahmi dan Ilham, 2021)",
                          "ISU FKP-I3: pedoman memakai \"dan\" untuk dua penulis tetapi \"et al.\" (bukan \"dkk.\") untuk lebih dari dua"),
    "citation.parenthetical_conjunction": ("default", 18, "(Zulfahmi dan Ilham, 2021)", None),
    "bibliography.title": ("DAFTAR PUSTAKA", 33, "DAFTAR PUSTAKA", None),
    "bibliography.hanging_indent": (L(1.25, "cm"), 15, "Daftar pustaka disusun menurut abjad nama penulis pertama",
                                    "ISU FKP-I3: contoh memakai indentasi gantung, besarnya tidak disebut; usulan 1,25 cm"),
    "abstract.max_words": (300, 11, "Panjang abstrak antara 250-300 kata", "Minimal 250 kata belum dapat diperiksa sistem"),
    "cover.title_font_size": (L(16, "pt"), 24, "Times New Roman 16-18, jumlah kata maksimal 20", "Pedoman memberi rentang 16–18 pt; dipilih 16 pt agar judul 20 kata muat"),
    "cover.doctype_font_size": (L(14, "pt"), 24, "SKRIPSI (center, capital, bold, Times New Roman 14)", None),
    "cover.purpose_font_size": (L(12, "pt"), 24, "gelar Sarjana Perikanan/Kelautan (center, Times New Roman 12)", None),
    "cover.name_font_size": (L(14, "pt"), 24, "NAMA NIM (center, capital, bold, Times New Roman 14)", None),
    "cover.footer_font_size": (L(12, "pt"), 24, "BULAN, TAHUN (center, bold, capital, Times New Roman 12)", None),
    "cover.title_top_space": (1, 24, "Lampiran 1b Cover Skripsi", "ISU FKP-I1: jarak tidak disebut; contoh: judul di baris teratas"),
    "cover.block_gap": (2, 24, "Lampiran 1b Cover Skripsi", "ISU FKP-I1: jarak antarblok sampul tidak disebut; usulan dari contoh"),
    "approval.by_font_size": (L(12, "pt"), 29, "Lampiran 2e Halaman pengesahan Laporan Skripsi (setelah sidang)",
                              "ISU FKP-I1: ukuran \"Oleh\" dan identitas tidak disebut; usulan ukuran isi 12 pt"),
    "approval.identity_indent": (L(3.5, "cm"), 29, "Lampiran 2e Halaman pengesahan Laporan Skripsi (setelah sidang)",
                                 "Contoh: blok Nama/NIM/Program Studi menjorok ±3,5 cm dari margin kiri"),
    "approval.heading_font_size": (L(14, "pt"), 29, "PENGESAHAN (center, bold, capital, Times New Roman 14)", None),
    "approval.title_font_size": (L(16, "pt"), 29, "WILAYAH PESISIR KOTA SABANG (center, bold, capital, Times New Roman 16)", None),
}

ISSUES = [
    {"code": "FKP-I1", "pages": [13, 17, 30], "location": "hlm. 7 & 11 (PDF 13 & 17)",
     "description": "Beberapa jarak dan gaya tidak diatur tegas: jarak setelah sub bab dan sub-sub bab, jarak sebelum/sesudah tabel dan gambar, spasi isi tabel, keterangan dua baris, huruf tebal label keterangan, ukuran catatan tabel, perataan judul lampiran, kutipan langsung panjang",
     "proposed_resolution": "Pakai usulan yang tertulis di catatan setiap aturan (jarak baris isi 1,5 spasi; isi tabel, keterangan, dan kutipan 1 spasi; label tidak tebal; catatan tabel 10 pt; lampiran rata kiri), lalu sesuaikan dengan contoh skripsi FKP yang diterima"},
    {"code": "FKP-I2", "pages": [17], "location": "seluruh pedoman",
     "description": "Penulisan persamaan matematika (perataan, indentasi, penomoran) tidak diatur",
     "proposed_resolution": "Persamaan di tengah tanpa indentasi, diberi nomor per bab seperti tabel dan gambar"},
    {"code": "FKP-I3", "pages": [15, 18], "location": "hlm. 9 & 12 (PDF 15 & 18)",
     "description": "Gaya sitasi: dua penulis memakai \"dan\" tetapi lebih dari dua memakai \"et al.\"; format daftar pustaka (Nama, Inisial. Tahun. Judul. Jurnal. Vol(No): hlm.) tidak sama persis dengan gaya author-year bawaan; besar indentasi gantung tidak disebut",
     "proposed_resolution": "Sementara pakai author-year berbahasa Indonesia (\"dan\", \"dkk.\") dengan indentasi gantung 1,25 cm; gaya khusus FKP menyusul bila disetujui"},
    {"code": "FKP-I4", "pages": [19, 33], "location": "hlm. 13 (PDF 19) vs Lampiran Daftar Isi (PDF 33)",
     "description": "Penomoran halaman awal: teks menyebut halaman judul dihitung i tetapi tidak ditulis, sedangkan contoh Daftar Isi memberi PENGESAHAN nomor i",
     "proposed_resolution": "Ikuti teks aturan: halaman sampul dihitung i tanpa nomor, pengesahan ii dan seterusnya"},
    {"code": "FKP-I5", "pages": [17], "location": "hlm. 11 (PDF 17)",
     "description": "Jumlah halaman maksimum 70 (termasuk lampiran), kertas sampul Buffalo biru laut dan pembatas bab kertas doorslag biru belum dapat diperiksa atau dicetak sistem",
     "proposed_resolution": "Ditampilkan sebagai panduan bagi mahasiswa; tidak diperiksa otomatis"},
    {"code": "FKP-I6", "pages": [11, 17, 29], "location": "pembanding: Buku Panduan Penulisan Skripsi Prodi BDP Juni 2023",
     "description": "Buku Panduan Penulisan Skripsi Prodi Budidaya Perairan FKP (Juni 2023, 25 hlm.) berbeda dari pedoman "
                    "2024 ini: jarak baris 2 spasi (2024: 1,5), alinea baru menjorok 6-8 ketukan (2024: rata kiri), "
                    "jarak antarparagraf tidak disebut (2024: 6 pt), abstrak 300-500 kata pada teks tetapi 250-300 kata "
                    "pada contoh (2024: 250-300), judul ABSTRAK 16 pt, judul sampul 16-20 pt, ada halaman Ucapan "
                    "Terimakasih, dan Bab V \"KESIMPULAN\" (2024: PENUTUP). Hal yang tidak diatur pedoman 2024 (perataan judul "
                    "lampiran, keterangan satu spasi, tabel tanpa garis vertikal) sejalan dengan panduan 2023",
     "proposed_resolution": "Ikuti pedoman 2024 (Keputusan Rektor, lebih baru) untuk semua prodi FKP; panduan 2023 hanya "
                            "menguatkan usulan pada hal yang tidak diatur pedoman 2024"},
]

INSTITUTION = ["Program Studi {study_program}", FACULTY, "Universitas Syiah Kuala", "Darussalam, Banda Aceh", "{month}, {year}"]
PURPOSE = "Diajukan untuk melengkapi tugas-tugas dan\nmemenuhi syarat-syarat guna memperoleh\ngelar {degree}"
IDENTITY = ["Nama|{author}", "NIM|{student_id}", "Program Studi|{study_program}"]
PEMBIMBING = ["Pembimbing I,|{supervisors.0.name}|NIP. {supervisors.0.nip}",
              "Pembimbing II,|{supervisors.1.name}|NIP. {supervisors.1.nip}"]
KOORDINATOR = (f"Koordinator Program Studi {{study_program}}\n{FACULTY}\nUniversitas Syiah Kuala,"
               "|{program_coordinator.name}|NIP. {program_coordinator.nip}")
DEKAN = f"Dekan\n{FACULTY}\nUniversitas Syiah Kuala,|{{dean.name}}|NIP. {{dean.nip}}"


def title_page(doc_type: str, page: int, quote: str) -> dict:
    return {"key": "title_page", "kind": "generated", "source": "title_page", "required": True,
            "toc_title": None, "hide_page_number": True,
            "requires_metadata": ["title", "author", "student_id", "degree", "study_program", "month", "year"],
            "params": {"doc_type": doc_type, "purpose": PURPOSE, "by_label": "Oleh :", "logo_asset": "logo",
                       "logo_width": "5cm", "institution_lines": INSTITUTION},
            "source_ref": {"page": page, "quote": quote}}


def chapter(n: int, title: str, page: int, quote: str, headings: list[str] | None = None) -> dict:
    item = {"key": f"chapter_{n}", "kind": "editable", "render_as": "chapter", "title": title, "title_locked": True,
            "required": True, "min": 1, "max": 1}
    if headings:
        item["default_headings"] = headings
    item["source_ref"] = {"page": page, "quote": quote}
    return item


LISTS = [
    {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "DAFTAR ISI"},
    {"key": "lot", "kind": "generated", "source": "list_of_tables", "toc_title": "DAFTAR TABEL", "min_items": 1,
     "source_ref": {"page": 11, "quote": "Daftar tabel memuat nomor urut, judul dan nomor halaman tabel"}},
    {"key": "lof", "kind": "generated", "source": "list_of_figures", "toc_title": "DAFTAR GAMBAR", "min_items": 1,
     "source_ref": {"page": 11, "quote": "Daftar gambar berisi nomor urut, judul dan nomor halaman gambar"}},
    {"key": "loa", "kind": "generated", "source": "list_of_appendices", "toc_title": "DAFTAR LAMPIRAN", "min_items": 1,
     "source_ref": {"page": 33, "quote": "DAFTAR LAMPIRAN"}},
]
BAB1 = chapter(1, "PENDAHULUAN", 11, "1.1 Latar Belakang 1.2 Rumusan Masalah 1.3 Tujuan Penelitian",
               ["Latar Belakang", "Rumusan Masalah", "Tujuan Penelitian", "Manfaat Penelitian"])
BAB2 = chapter(2, "TINJAUAN PUSTAKA", 12, "Tinjauan pustaka mengemukakan state of the art dalam bidang yang diteliti")
BIBLIOGRAPHY = {"key": "bibliography", "kind": "generated", "source": "bibliography", "required": True,
                "toc_title": "DAFTAR PUSTAKA"}
APPENDIX = {"key": "appendix", "kind": "editable", "render_as": "appendix", "toc_title": "LAMPIRAN", "repeatable": True,
            "min": 0, "max": None,
            "source_ref": {"page": 16, "quote": "Lampiran penelitian merupakan sumber penguat atau bukti fisik"}}

SKRIPSI = [
    title_page("SKRIPSI", 24, "Lampiran 1b Cover Skripsi"),
    {"key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
     "toc_title": "PENGESAHAN",
     "requires_metadata": ["title", "author", "student_id", "study_program", "supervisors.0.name", "dean.name",
                           "program_coordinator.name"],
     "params": {"heading": "PENGESAHAN\nSKRIPSI", "by_label": "Oleh", "identity": IDENTITY,
                "approve_label": "Disetujui:", "signatures_1": PEMBIMBING,
                "acknowledge_label": "Diketahui:", "signatures_2": [DEKAN, KOORDINATOR],
                "footer": ["Lulus ujian skripsi pada hari {passed_date}"]},
     "source_ref": {"page": 29, "quote": "Lampiran 2e Halaman pengesahan Laporan Skripsi (setelah sidang)"}},
    {"key": "abstract_id", "kind": "editable", "render_as": "abstract", "title": "ABSTRAK", "title_locked": True,
     "toc_title": "ABSTRAK", "required": True, "min": 1, "max": 1, "requires_metadata": ["keywords_id"],
     "params": {"keywords_field": "keywords_id", "keywords_label": "Kata kunci :"},
     "source_ref": {"page": 30, "quote": "Lampiran 3 Halaman abstrak"}},
    {"key": "abstract_en", "kind": "editable", "render_as": "abstract", "title": "ABSTRACT", "title_locked": True,
     "toc_title": "ABSTRACT", "required": True, "min": 1, "max": 1, "requires_metadata": ["keywords_en"],
     "params": {"keywords_field": "keywords_en", "keywords_label": "Keywords:"},
     "source_ref": {"page": 31, "quote": "Lampiran 4 Halaman Abstract"}},
    {"key": "foreword", "kind": "editable", "render_as": "unnumbered_chapter", "title": "KATA PENGANTAR",
     "title_locked": True, "toc_title": "KATA PENGANTAR", "required": True, "min": 1, "max": 1,
     "source_ref": {"page": 32, "quote": "Lampiran 5 Halaman kata pengantar"}},
    *LISTS,
    BAB1,
    BAB2,
    chapter(3, "METODE PENELITIAN", 12, "3.1 Lokasi dan Waktu Penelitian 3.2 Alat dan Bahan Penelitian",
            ["Lokasi dan Waktu Penelitian", "Alat dan Bahan Penelitian", "Prosedur Penelitian",
             "Parameter Penelitian", "Analisa Data"]),
    chapter(4, "HASIL DAN PEMBAHASAN", 33, "BAB IV HASIL DAN PEMBAHASAN", ["Hasil Penelitian", "Pembahasan"]),
    chapter(5, "PENUTUP", 33, "BAB V PENUTUP", ["Kesimpulan", "Saran"]),
    BIBLIOGRAPHY,
    APPENDIX,
    {"key": "biodata", "kind": "editable", "render_as": "unnumbered_chapter", "title": "DAFTAR RIWAYAT HIDUP",
     "title_locked": True, "toc_title": None, "required": False, "min": 0, "max": 1,
     "source_ref": {"page": 34, "quote": "DAFTAR RIWAYAT HIDUP"}},
]

PROPOSAL = [
    title_page("PROPOSAL SKRIPSI", 23, "Lampiran 1a Cover Proposal"),
    {"key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
     "toc_title": "PENGESAHAN",
     "requires_metadata": ["title", "author", "student_id", "study_program", "supervisors.0.name",
                           "program_coordinator.name"],
     "params": {"heading": "PENGESAHAN\nPROPOSAL SKRIPSI", "by_label": "Oleh", "identity": IDENTITY,
                "approve_label": "Disetujui:", "signatures_1": PEMBIMBING,
                "acknowledge_label": "Diketahui:", "signatures_2": [KOORDINATOR]},
     "source_ref": {"page": 26, "quote": "Lampiran 2b Halaman Pengesahan Proposal Skripsi (setelah seminar proposal)"}},
    *LISTS,
    BAB1,
    BAB2,
    chapter(3, "METODE PENELITIAN", 12, "3.6 Jadwal Kegiatan Penelitian (Khusus untuk Proposal Penelitian)",
            ["Lokasi dan Waktu Penelitian", "Alat dan Bahan Penelitian", "Prosedur Penelitian",
             "Parameter Penelitian", "Analisa Data", "Jadwal Kegiatan Penelitian"]),
    BIBLIOGRAPHY,
    APPENDIX,
]


def rules() -> dict:
    out = {}
    for i, (key, (value, page, quote, note)) in enumerate(sorted(RULES.items()), start=1):
        out[key] = {"value": value, "status": "extracted",
                    "source": {"guideline_rule_id": f"{GUIDELINE}-R{i:03d}", "page": page, "quote": quote,
                               "inherited_from": None, "note": note}}
    return out


def template(code: str, name: str, document_type: str, structure: list[dict]) -> dict:
    return {
        "schema_version": "1.0.0",
        "template": {
            "code": code, "name": name, "university": "Universitas Syiah Kuala", "faculty": FACULTY,
            "study_program": None, "document_type": document_type, "variant": None, "version": "0.1.0",
            "status": "draft", "is_dummy": False, "layout_pack": {"name": "basic", "version": "0.2.0"},
            "guideline": {"id": GUIDELINE, "title": FULL, "issued": "2024-10-01", "scope": "faculty"},
        },
        "rules": rules(),
        "structure": structure,
    }


# Satu template fakultas per jenis dokumen untuk keempat prodi FKP (pedoman sama; prodi dari data dokumen).
OUTPUTS = {
    "skripsi.json": template("FKP-USK-2024-SKRIPSI", f"Template Tugas Akhir - {FULL}", "undergraduate_thesis", SKRIPSI),
    "proposal-skripsi.json": template("FKP-USK-2024-PROPOSAL", f"Template Tugas Akhir - {FULL}",
                                      "undergraduate_thesis_proposal", PROPOSAL),
}

SEED = Path(__file__).resolve().parents[2] / "apps" / "api" / "seed" / "fkp-usk-2024" / "guideline.json"
GUIDELINE_SEED = {
    "_note": "Dibangun oleh poc/scripts/build_fkp_template.py. Aturan diambil dari template di template-library agar provenance tunggal.",
    "university_code": "USK",
    "faculty_code": "FKP",
    "guideline": {
        "code": GUIDELINE, "title": FULL, "issuer": "Rektor Universitas Syiah Kuala",
        "document_number": "4126/UN11/KPT/2024", "issued_on": "2024-10-01", "effective_from": "2024-10-01",
        "page_count": 35, "printed_page_offset": 6, "status": "active",
        "notes": "Panduan Penulisan Tugas Akhir Mahasiswa FKP USK, ditetapkan Keputusan Rektor 1 Oktober 2024. "
                 "Halaman PDF = halaman tercetak + 6.",
    },
    "template_files": [f"template-library/{LIB.name}/{name}" for name in OUTPUTS],
    "extraction_method": "ai_assisted",
    "issues_decision": "Usulan sementara, belum diputuskan pemilik pedoman FKP.",
    "issues": ISSUES,
}

if __name__ == "__main__":
    SEED.parent.mkdir(parents=True, exist_ok=True)
    SEED.write_text(json.dumps(GUIDELINE_SEED, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    LIB.mkdir(parents=True, exist_ok=True)
    for old in LIB.glob("*.json"):
        if old.name not in OUTPUTS:
            old.unlink()
    for name, snap in OUTPUTS.items():
        (LIB / name).write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{LIB / name} ({len(snap['rules'])} aturan, {len(snap['structure'])} bagian)")
    print(f"{SEED} ({len(ISSUES)} isu)")

    # Template Magister (Tesis) di folder yang sama
    add_magister(LIB / "skripsi.json", SEED, issue_code="FKP-I7", official=False, pages=None)
