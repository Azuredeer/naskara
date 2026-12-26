"""Bangun template draf Tugas Akhir (Skripsi) & Proposal Penelitian dari Buku Panduan Penulisan Karya Ilmiah FKG USK.

Sumber: Buku-Panduan-Penulisan-Karya-Ilmiah-FKG-USK-2026-Final-Revisi.pdf (Program Studi Pendidikan Dokter Gigi,
revisi Januari 2026, Tahun Akademik 2026-2027, 89 hlm.), diunggah admin ke pedoman FKG-USK. Nomor halaman = halaman
FISIK PDF (halaman tercetak + 8), sehingga penampil PDF di menu Pedoman langsung membuka halaman yang benar. Kutipan
disalin persis dari teks PDF agar lulus pemeriksaan kutipan otomatis.

FKG hanya punya satu prodi sarjana (Pendidikan Dokter Gigi) dan buku panduan ini berlaku untuk seluruh karya ilmiah
fakultas, sehingga dibuat satu template fakultas per jenis dokumen (prodi diambil dari data dokumen). Naskah
Seminar Hasil memakai template Tugas Akhir (format sama, pedoman 5.4.14).

Status semua aturan: `extracted` (belum diverifikasi approver, ADR-004): template TIDAK dapat diterbitkan sampai
setiap aturan disetujui. Nilai yang tidak diatur tegas oleh pedoman atau belum dapat dibentuk layout pack diberi
catatan "ISU FKG-I#" dan dicatat sebagai isu pedoman (apps/api/seed/fkg-usk-2026/guideline.json).

Jalankan:  python poc/scripts/build_fkg_template.py
Output:    template-library/fakultas-kedokteran-gigi/{tugas-akhir,proposal-tugas-akhir}.json
"""

import json
from pathlib import Path

from magister import add_magister

LIB = Path(__file__).resolve().parents[2] / "template-library" / "fakultas-kedokteran-gigi"
GUIDELINE = "FKG-USK"
FACULTY = "Fakultas Kedokteran Gigi"
FULL = f"{FACULTY} - Universitas Syiah Kuala"
NBSP = "\u00a0"  # baris kosong untuk ruang tanda tangan pada teks kaki halaman


def L(a, u):
    return {"amount": a, "unit": u}


# Kutipan yang dipakai berulang (halaman fisik PDF = tercetak + 8)
P34_BAB = "Judul bab diketik dengan huruf KAPITAL, tebal, Times New Roman, font 12, center"
P34_SUB = "Sub Bab diketik mulai dari batas kiri, Times New Roman, font 12, bold"
P34_PARAGRAF = "Paragraf baru dimulai dari batas tepi kiri penulisan"
P38_DERAJAT = "Tingkatan sub bab maksimal 3 derajat"
P38_BAB_ARAB = "Judul bab selalu diawali penulisan kata ‘BAB’ lalu angka Arab"
P39_NOMOR = "Nomor tabel dan gambar harus menyertakan nomor bab tabel dan gambar tersebut berada"
P40_TABEL = "Tabel: judul ditulis di atas tabel, rata kiri berjarak 1,5 spasi terhadap tabel"
P40_GAMBAR = "Gambar: judul ditulis di bawah gambar berjarak 1,5 spasi, simetris (center)"
P40_TANPA_TITIK = "Tabel dan gambar diberi nomor Arab dan menyesuaikan dengan Bab, diakhir tanpa titik"
P40_DUA_BARIS = "maka penulisannya rata kiri kanan (justify) dan diketik dengan satu spasi"
P42_VANCOUVER = "dalam hal ini FKG USK menganut sistem Vancouver"
P49_LAMPIRAN = "Nomor dan judul lampiran ditulis di sudut kanan bawah halaman"
P53_SAMPUL = "(center, bold, capital, 14 Times New Roman)"
P62_TOC = "Lampiran 8: Contoh Daftar Isi"

# rule_key: (nilai, halaman PDF, kutipan, catatan). Catatan "ISU FKG-I#" = tidak diatur tegas / belum didukung.
RULES = {
    "document.language": ("indonesian", 41, "harus merupakan kata baku yang merujuk pada kamus besar bahasa indonesia (KBBI)", None),
    "page.paper_size": ("A4", 33, "Ukuran kertas A4 (21 cm x 29,7 cm)", None),
    "page.orientation": ("portrait", 33, "Ukuran kertas A4 (21 cm x 29,7 cm)", "Lebar 21 cm × tinggi 29,7 cm = potret"),
    "page.margin_top": (L(3, "cm"), 33, "Batas atas : 3 cm dari tepi kertas", None),
    "page.margin_bottom": (L(3, "cm"), 33, "Batas bawah : 3 cm dari tepi kertas", None),
    "page.margin_left": (L(4, "cm"), 33, "4 cm (termasuk 1 cm untuk penjilidan) dari tepi kertas", None),
    "page.margin_right": (L(3, "cm"), 33, "Batas kanan : 3 cm dari tepi kertas", None),
    "typography.font_family": ("TeX Gyre Termes", 34, "Huruf yang digunakan adalah jenis Times New Roman 12 poin",
                               "Times New Roman diganti klon metrik bebas lisensi TeX Gyre Termes (ukuran huruf identik)"),
    "typography.font_size": (L(12, "pt"), 34, "Huruf yang digunakan adalah jenis Times New Roman 12 poin", None),
    "typography.line_spacing": (1.5, 34, "Pengetikan dilakukan dengan spasi 1,5 (line spacing = 1.5 lines)", None),
    "paragraph.alignment": ("justify", 34, "diketik rapi (rata kiri kanan – justify)", None),
    "paragraph.first_line_indent": (L(0, "cm"), 34, P34_PARAGRAF, "Paragraf tanpa indentasi baris pertama"),
    "paragraph.indent_after_heading": (False, 34, P34_PARAGRAF, "Paragraf setelah judul juga tanpa indentasi"),
    "paragraph.space_after": (L(12, "pt"), 34, "Antar paragraf diberi spasi 1,5",
                              "ISU FKG-I1: \"spasi 1,5\" antarparagraf tidak menyebut besar jarak tambahan; usulan satu baris kosong (12 pt)"),
    "heading.chapter.label_prefix": ("BAB", 38, P38_BAB_ARAB, None),
    "heading.chapter.number_style": ("arabic", 38, P38_BAB_ARAB, "Contoh: BAB 1 PENDAHULUAN"),
    "heading.chapter.alignment": ("center", 34, P34_BAB, None),
    "heading.chapter.font_size": (L(12, "pt"), 34, P34_BAB, None),
    "heading.chapter.uppercase": (True, 34, P34_BAB, None),
    "heading.section.font_size": (L(12, "pt"), 34, P34_SUB, None),
    "heading.section.uppercase": (False, 34, "Semua kata dimulai dengan huruf besar kecuali data penghubung",
                                  "Sub bab ditulis Huruf Awal Kapital, bukan seluruhnya kapital"),
    "heading.numbering_depth": (3, 38, P38_DERAJAT, "Contoh: 1.1, 1.1.1, 1.1.2.1"),
    "heading.max_level": (3, 38, P38_DERAJAT, None),
    "heading.appendix.label_prefix": ("Lampiran", 49, P49_LAMPIRAN, None),
    "heading.appendix.number_style": ("arabic", 53, "Lampiran 1: Contoh Halaman Sampul", None),
    "heading.appendix.alignment": ("left", 49, P49_LAMPIRAN,
                                   "ISU FKG-I2: nomor & judul lampiran di sudut kanan bawah halaman belum didukung; sementara rata kiri di atas"),
    "spacing.chapter_number_to_title": (1.5, 34, "Jarak antara bab dan judul bab 1,5 spasi", None),
    "spacing.chapter_title_after": (3, 34, "Jarak antara judul bab dengan sub bab 3 spasi", None),
    "spacing.section_before": (3, 34, "Jarak antar sub bab 3 spasi", None),
    "spacing.section_after": (1.5, 34, "Jarak antara 2 baris pada bagian inti penulisan dibuat 1,5 spasi",
                              "ISU FKG-I1: jarak setelah sub bab tidak disebut; usulan = jarak baris isi"),
    "spacing.subsection_before": (1.5, 34, "Jarak antara 2 baris pada bagian inti penulisan dibuat 1,5 spasi",
                                  "ISU FKG-I1: jarak sub-sub bab tidak disebut; usulan = jarak baris isi"),
    "spacing.subsection_after": (1.5, 34, "Jarak antara 2 baris pada bagian inti penulisan dibuat 1,5 spasi",
                                 "ISU FKG-I1: jarak sub-sub bab tidak disebut; usulan = jarak baris isi"),
    "spacing.heading_multiline": (1, 38, "dan satu spasi simetris tengah (center), jika lebih dari satu baris", None),
    "spacing.float_before": (3, 40, "Peletakan tabel atau gambar, berjarak 3 (tiga) spasi setelah teks", None),
    "spacing.float_after": (1.5, 40, "dilanjutkan dengan jarak 1,5 spasi dari baris terakhir judul gambar", None),
    "spacing.caption_multiline": (1, 40, P40_DUA_BARIS, None),
    "spacing.table_content": (1, 40, "tidak boleh lebih kecil dari 10 poin (ukuran sebenarnya) dan spasi 1", None),
    "spacing.abstract": (1, 37, "Maksimum 250 kata dalam satu paragraf, diketik dengan tipe Times New Roman 12 poin, spasi tunggal", None),
    "spacing.toc": (1, 37, "Semua huruf ditulis dengan jenis Times New Roman 12 poin dengan spasi tunggal", None),
    "spacing.toc_chapter_gap": (1, 62, P62_TOC, "Contoh Daftar Isi: satu baris kosong sebelum setiap BAB"),
    "spacing.quote": (1.5, 44, "tetap dalam jarak 1,5 spasi (seperti teks)",
                      "Kutipan langsung panjang (> 40 kata) menjorok 5 ketukan dari margin kiri"),
    "spacing.bibliography": (1, 46, "lengkap dan konsisten dengan menggunakan sistem Vancouver",
                             "ISU FKG-I3: jarak baris daftar pustaka tidak disebut; usulan 1 spasi"),
    "pagination.front_matter_style": ("roman_lower", 35, "menggunakan angka romawi kecil (i, ii, iii, iv)", None),
    "pagination.front_matter_position": ("bottom_center", 35, "Letak angka romawi kecil berada di tengah 2,5 cm dari tepi bawah kertas", None),
    "pagination.main_matter_style": ("arabic", 35, "menggunakan angka latin (1,2,3, dan seterusnya)", None),
    "pagination.main_matter_position": ("top_right", 35, "Letak Angka Latin berada di sudut kanan atas", None),
    "pagination.chapter_page_position": ("bottom_center", 35,
                                         "Khusus untuk halaman pertama setiap bab, penomorannya diletakkan di tengah", None),
    "pagination.footer_distance": (L(2.5, "cm"), 35, "Letak angka romawi kecil berada di tengah 2,5 cm dari tepi bawah kertas", None),
    "caption.figure.label": ("Gambar", 40, P40_GAMBAR, None),
    "caption.figure.position": ("below", 40, P40_GAMBAR, None),
    "caption.table.label": ("Tabel", 40, P40_TABEL, None),
    "caption.table.position": ("above", 40, P40_TABEL, None),
    "caption.label_separator": ("space", 40, P40_TANPA_TITIK, "\"Tabel 4.1 Rerata …\": nomor diikuti spasi, tanpa titik"),
    "caption.label_bold": (False, 40, P40_TANPA_TITIK, "ISU FKG-I1: huruf tebal label tidak disebut; usulan tidak tebal"),
    "caption.single_line_center": (True, 40, P40_GAMBAR,
                                   "ISU FKG-I4: judul gambar di tengah, judul tabel rata kiri; layout pack memakai satu aturan untuk keduanya"),
    "caption.multiline_hang": (False, 40, P40_DUA_BARIS, "Baris kedua judul mulai dari margin, tidak menjorok"),
    "caption.font_size": (L(12, "pt"), 40, "judul tabel ditulis langsung mengikuti nomor tabelnya dengan jenis Times New Roman 12 poin", None),
    "table.note_font_size": (L(10, "pt"), 40, "Penulisan keterangan tabel dan gambar dengan Times New Roman 10 poin", None),
    "numbering.float_scope": ("per_chapter", 39, P39_NOMOR, None),
    "equation.alignment": ("left", 41, "dengan tabulasi 1,5 cm dari kiri dan harus mempunyai nomor", None),
    "equation.indent": (L(1.5, "cm"), 41, "dengan tabulasi 1,5 cm dari kiri dan harus mempunyai nomor", None),
    "equation.numbering_required": (True, 41, "dengan tabulasi 1,5 cm dari kiri dan harus mempunyai nomor",
                                    "Nomor (bab.urutan) rata kanan, mis. (5.1)"),
    "lists.toc_title": ("DAFTAR ISI", 62, P62_TOC, None),
    "lists.lof_title": ("DAFTAR GAMBAR", 65, "Contoh Daftar Gambar", None),
    "lists.lot_title": ("DAFTAR TABEL", 64, "Lampiran 9: Contoh Daftar Tabel", None),
    "lists.lol_title": ("DAFTAR LAMPIRAN", 26, "Daftar Lampiran (jika diperlukan)", None),
    "lists.page_column_header": ("Hal", 62, P62_TOC, "Kolom nomor halaman berjudul \"Hal\""),
    "lists.toc_chapter_page_numbers": (True, 62, P62_TOC, "Contoh: baris BAB diberi nomor halaman"),
    "citation.style": ("numeric", 42, P42_VANCOUVER,
                       "ISU FKG-I3: Vancouver = sitasi bernomor; nomor rujukan diletakkan setelah titik di akhir kalimat"),
    "citation.language": ("indonesian", 47, "sedang sisanya ditulis dengan dkk. atau et al.", None),
    "citation.parenthetical_conjunction": ("default", 42, P42_VANCOUVER, "Sitasi bernomor tidak memakai kata sambung"),
    "bibliography.title": ("DAFTAR PUSTAKA", 63, "DAFTAR PUSTAKA", None),
    "bibliography.hanging_indent": (L(1, "cm"), 46, "lengkap dan konsisten dengan menggunakan sistem Vancouver",
                                    "ISU FKG-I3: indentasi daftar pustaka tidak disebut; usulan 1 cm"),
    "abstract.max_words": (250, 28, "Panjang abstrak maksimal 250 kata", None),
    "abstract.keywords_max": (5, 28, "Jumlah kata kunci maksimal 5 kata", None),
    "cover.title_font_size": (L(14, "pt"), 53, P53_SAMPUL, None),
    "cover.doctype_font_size": (L(14, "pt"), 53, P53_SAMPUL, None),
    "cover.purpose_font_size": (L(12, "pt"), 54, "Diajukan sebagai salah satu syarat untuk memperoleh gelar",
                                "ISU FKG-I5: ukuran tidak disebut; usulan ukuran isi 12 pt"),
    "cover.name_font_size": (L(12, "pt"), 53, "Lampiran 1: Contoh Halaman Sampul",
                             "ISU FKG-I5: ukuran nama & NPM tidak disebut; usulan 12 pt"),
    "cover.footer_font_size": (L(12, "pt"), 53, "Lampiran 1: Contoh Halaman Sampul",
                               "ISU FKG-I5: ukuran nama institusi tidak disebut; usulan 12 pt"),
    "cover.title_top_space": (1, 53, "Lampiran 1: Contoh Halaman Sampul", "ISU FKG-I5: jarak tidak disebut; usulan dari contoh"),
    "cover.block_gap": (2, 53, "Lampiran 1: Contoh Halaman Sampul", "ISU FKG-I5: jarak antarblok sampul tidak disebut; usulan dari contoh"),
    "approval.heading_font_size": (L(12, "pt"), 36, "Times New Roman 12 poin dengan posisi di tengah-tengah halaman", None),
    "approval.title_font_size": (L(12, "pt"), 36, "Times New Roman 12 poin dengan posisi di tengah-tengah halaman", None),
    "approval.by_font_size": (L(12, "pt"), 36, "Times New Roman 12 poin dengan posisi di tengah-tengah halaman", None),
    "approval.identity_indent": (L(0, "cm"), 56, "Lampiran 3: Contoh Halaman Pengesahan", "Contoh: Nama/NPM mulai dari margin kiri"),
}

ISSUES = [
    {"code": "FKG-I1", "pages": [34, 40], "location": "hlm. 26 & 32 (PDF 34 & 40)",
     "description": "Beberapa jarak dan gaya tidak diatur tegas: besar jarak antarparagraf (\"diberi spasi 1,5\"), jarak "
                    "setelah sub bab dan sub-sub bab, huruf tebal label keterangan tabel/gambar",
     "proposed_resolution": "Antarparagraf satu baris kosong (12 pt), jarak setelah sub bab = jarak baris isi 1,5 spasi, "
                            "label keterangan tidak tebal; sesuaikan dengan contoh skripsi FKG yang diterima"},
    {"code": "FKG-I2", "pages": [33, 49, 52], "location": "hlm. 25, 41 & 44 (PDF 33, 49 & 52)",
     "description": "Belum dapat dibentuk layout pack: teks kaki \"Universitas Syiah Kuala\" (Arial 10 pt tebal, rata kanan) "
                    "dari Abstrak sampai Daftar Pustaka; nomor & judul lampiran di sudut kanan bawah halaman dan keterangan "
                    "\"(lanjutan)\" di kanan atas; nomor halaman inti 1,5 cm dari tepi atas",
     "proposed_resolution": "Sementara lampiran berjudul rata kiri di atas, tanpa teks kaki; nomor halaman inti kanan atas "
                            "pada posisi bawaan. Butuh fitur layout pack baru"},
    {"code": "FKG-I3", "pages": [42, 46], "location": "hlm. 34 & 38 (PDF 42 & 46)",
     "description": "Vancouver: nomor rujukan ditulis setelah titik di akhir kalimat dan daftar pustaka diurutkan menurut "
                    "nomor kemunculan; jarak baris dan indentasi daftar pustaka tidak disebut. Gaya numeric bawaan "
                    "mencetak nomor dalam kurung siku sebelum titik",
     "proposed_resolution": "Sementara gaya numeric (urut kemunculan), daftar pustaka 1 spasi dengan indentasi 1 cm; "
                            "gaya Vancouver khusus menyusul bila disetujui"},
    {"code": "FKG-I4", "pages": [40], "location": "hlm. 32 (PDF 40)",
     "description": "Judul tabel rata kiri, judul gambar di tengah, dan judul dua baris rata kiri kanan (justify); layout "
                    "pack memakai satu aturan perataan untuk keduanya dan baris lanjutan rata kiri",
     "proposed_resolution": "Sementara judul satu baris di tengah untuk tabel dan gambar"},
    {"code": "FKG-I5", "pages": [26, 35, 53, 54], "location": "hlm. 18, 27, 45 & 46 (PDF 26, 35, 53 & 54)",
     "description": "Halaman sampul: diameter logo 5,0 cm (5.1.1) tetapi 2,5 cm (5.4.4, sampul tebal); \"UNIVERSITAS SYIAH "
                    "KUALA\" di baris teratas dan logo di bawahnya belum dapat disusun (urutan sampul layout pack: judul, "
                    "jenis, tujuan, nama, logo, institusi); ukuran nama, NPM, dan institusi tidak disebut",
     "proposed_resolution": "Logo 5 cm pada halaman judul; urutan sampul bawaan; ukuran 12 pt. Sampul karton linen hijau tua "
                            "dengan tinta emas dicetak di luar sistem"},
    {"code": "FKG-I6", "pages": [26, 28, 37, 60, 62], "location": "hlm. 18, 20, 29, 52 & 54 (PDF 26, 28, 37, 60 & 62)",
     "description": "Urutan bagian awal di 5.1 (Persetujuan, Pengesahan, Orisinalitas, Kata Pengantar, Publikasi, Abstrak) "
                    "berbeda dari contoh Daftar Isi (Sampul, Judul, Orisinalitas, Persetujuan, Pengesahan, ...). Identitas "
                    "Nama, Program Studi, dan Judul di atas abstrak, teks orisinalitas rata tengah 2 spasi, Daftar "
                    "Persamaan/Notasi, serta kertas pembatas bab doorslag hijau belum didukung",
     "proposed_resolution": "Ikuti urutan teks 5.1; identitas abstrak ditulis mahasiswa di awal isi abstrak; Daftar Istilah "
                            "disediakan sebagai bagian opsional"},
]

INSTITUTION = ["Program Studi {study_program}", FACULTY, "Universitas Syiah Kuala", "Darussalam - Banda Aceh",
               "{month} {year}"]
PURPOSE = "Diajukan sebagai salah satu syarat untuk memperoleh gelar\n{degree}"
IDENTITY = ["Nama|{author}", "NPM|{student_id}", "Program Studi|{study_program}"]
PEMBIMBING = ["Pembimbing I|{supervisors.0.name}|NIP. {supervisors.0.nip}",
              "Pembimbing II|{supervisors.1.name}|NIP. {supervisors.1.nip}"]
DEKAN_FOOTER = ["Mengetahui:", f"Dekan {FACULTY}", "Universitas Syiah Kuala", NBSP, NBSP, "{dean.name}", "NIP. {dean.nip}"]


def title_page(doc_type: str, page: int, quote: str) -> dict:
    return {"key": "title_page", "kind": "generated", "source": "title_page", "required": True,
            "toc_title": None, "hide_page_number": True,
            "requires_metadata": ["title", "author", "student_id", "degree", "study_program", "month", "year"],
            "params": {"doc_type": doc_type, "purpose": PURPOSE, "by_label": "", "logo_asset": "logo",
                       "logo_width": "5cm", "institution_lines": INSTITUTION},
            "source_ref": {"page": page, "quote": quote}}


def persetujuan(doc_label: str) -> dict:
    return {"key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
            "toc_title": "HALAMAN PERSETUJUAN",
            "requires_metadata": ["title", "author", "student_id", "supervisors.0.name", "dean.name"],
            "params": {"heading": f"HALAMAN PERSETUJUAN\n{doc_label} DENGAN JUDUL:",
                       "by_label": "Telah disetujui tanggal: {approved_date}", "identity": IDENTITY[:2],
                       "approve_label": "", "signatures_1": PEMBIMBING, "footer": DEKAN_FOOTER, "line_spacing": "1"},
            "source_ref": {"page": 55, "quote": "Lampiran 2: Contoh Halaman Persetujuan"}}


def chapter(n: int, title: str, page: int, quote: str, headings: list[str] | None = None) -> dict:
    item = {"key": f"chapter_{n}", "kind": "editable", "render_as": "chapter", "title": title, "title_locked": True,
            "required": True, "min": 1, "max": 1}
    if headings:
        item["default_headings"] = headings
    item["source_ref"] = {"page": page, "quote": quote}
    return item


FOREWORD = {"key": "foreword", "kind": "editable", "render_as": "unnumbered_chapter", "title": "KATA PENGANTAR",
            "title_locked": True, "toc_title": "KATA PENGANTAR", "required": True, "min": 1, "max": 1,
            "source_ref": {"page": 58, "quote": "Lampiran 5: Contoh Kata Pengantar"}}
LISTS = [
    {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "DAFTAR ISI"},
    {"key": "lot", "kind": "generated", "source": "list_of_tables", "toc_title": "DAFTAR TABEL", "min_items": 1,
     "source_ref": {"page": 26, "quote": "Daftar Tabel (jika diperlukan)"}},
    {"key": "lof", "kind": "generated", "source": "list_of_figures", "toc_title": "DAFTAR GAMBAR", "min_items": 1,
     "source_ref": {"page": 26, "quote": "Daftar Gambar (jika diperlukan)"}},
    {"key": "loa", "kind": "generated", "source": "list_of_appendices", "toc_title": "DAFTAR LAMPIRAN", "min_items": 1,
     "source_ref": {"page": 26, "quote": "Daftar Lampiran (jika diperlukan)"}},
    {"key": "glossary", "kind": "editable", "render_as": "unnumbered_chapter", "title": "DAFTAR ISTILAH",
     "title_locked": True, "toc_title": "DAFTAR ISTILAH", "required": False, "min": 0, "max": 1,
     "source_ref": {"page": 67, "quote": "Contoh Daftar Istilah"}},
]
BAB1 = chapter(1, "PENDAHULUAN", 29,
               "Bab 1 Pendahuluan berisi landasan pemikiran atau latar belakang, rumusan masalah, tujuan penelitian, dan manfaat penelitian",
               ["Latar Belakang", "Rumusan Masalah", "Tujuan Penelitian", "Manfaat Penelitian"])
BAB2 = chapter(2, "TINJAUAN PUSTAKA", 30, "Tinjauan pustaka mengemukakan state of the art dalam bidang yang diteliti")
BAB3 = chapter(3, "KERANGKA KONSEP DAN HIPOTESIS", 30, "Bab 3 Kerangka Konsep dan Hipotesis menjelaskan konsep penelitian",
               ["Kerangka Konsep", "Definisi Operasional", "Hipotesis"])
BAB4 = chapter(4, "METODE PENELITIAN", 31, "Metode Penelitian juga menjelaskan tentang desain penelitian, tempat dan waktu penelitian",
               ["Desain Penelitian", "Tempat dan Waktu Penelitian", "Populasi dan Sampel Penelitian",
                "Alat dan Bahan Penelitian", "Jenis dan Cara Pengumpulan Data", "Analisis Data", "Alur Penelitian",
                "Etika Penelitian"])
BIBLIOGRAPHY = {"key": "bibliography", "kind": "generated", "source": "bibliography", "required": True,
                "toc_title": "DAFTAR PUSTAKA",
                "source_ref": {"page": 33, "quote": "minimal 20 buah judul dengan teknik penulisan Vancouver"}}
APPENDIX = {"key": "appendix", "kind": "editable", "render_as": "appendix", "toc_title": "LAMPIRAN", "repeatable": True,
            "min": 0, "max": None,
            "source_ref": {"page": 33, "quote": "Lampiran penelitian merupakan sumber penguat atau bukti fisik"}}

TUGAS_AKHIR = [
    title_page("SKRIPSI", 54, "Contoh Halaman Sampul Skripsi"),
    persetujuan("SKRIPSI"),
    {"key": "approval_page_2", "kind": "generated", "source": "approval_page", "required": True,
     "toc_title": "HALAMAN PENGESAHAN",
     "requires_metadata": ["title", "author", "student_id", "study_program", "supervisors.0.name"],
     "params": {"heading": "HALAMAN PENGESAHAN", "by_label": "", "identity": IDENTITY,
                "approve_label": "Telah berhasil dipertahankan di hadapan Dewan Penguji dan diterima sebagai bagian "
                                 "persyaratan yang diperlukan untuk memperoleh gelar Sarjana pada Program Studi "
                                 "{study_program} Fakultas Kedokteran Gigi Universitas Syiah Kuala.\n" + NBSP + "\nDEWAN PENGUJI",
                "signatures_1": PEMBIMBING,
                "acknowledge_label": "", "signatures_2": ["Penguji I||NIP.", "Penguji II||NIP."],
                "footer": ["Ditetapkan di: Banda Aceh", "Tanggal: {passed_date}"], "line_spacing": "1"},
     "source_ref": {"page": 56, "quote": "Lampiran 3: Contoh Halaman Pengesahan"}},
    {"key": "originality_statement", "kind": "generated", "source": "statement", "required": True,
     "title": "HALAMAN PERNYATAAN ORISINALITAS", "toc_title": "HALAMAN PERNYATAAN ORISINALITAS",
     "requires_metadata": ["author", "student_id"],
     "params": {"intro": "Skripsi ini adalah hasil karya saya sendiri, dan semua sumber baik yang dikutip maupun "
                         "dirujuk telah saya nyatakan dengan benar.",
                "identity": ["Nama|{author}", "NPM|{student_id}", "Tanda Tangan|", "Tanggal|{signed_date}"],
                "identity_line_spacing": "2"},
     "source_ref": {"page": 57, "quote": "Lampiran 4: Contoh Halaman Pernyataan Orisinalitas"}},
    FOREWORD,
    {"key": "publication_statement", "kind": "generated", "source": "statement", "required": True,
     "title": "HALAMAN PERNYATAAN PERSETUJUAN PUBLIKASI SKRIPSI",
     "toc_title": "HALAMAN PERNYATAAN PERSETUJUAN PUBLIKASI SKRIPSI",
     "requires_metadata": ["author", "student_id", "study_program", "title"],
     "params": {"intro": "Sebagai civitas akademik Universitas Syiah Kuala, saya yang bertanda tangan di bawah ini:",
                "identity": ["Nama|{author}", "NPM|{student_id}", "Program Studi|{study_program}", "Departemen|",
                             f"Fakultas|{FACULTY}", "Jenis karya|Skripsi"],
                "identity_line_spacing": "1", "paragraph_gap": "0",
                "paragraphs": ["Demi pengembangan ilmu pengetahuan, menyetujui untuk memberikan kepada Universitas Syiah "
                               "Kuala Hak Bebas Royalti Non-eksklusif (Non-exclusive Royalty-Free Right) atas karya ilmiah "
                               "saya yang berjudul: {title}",
                               "beserta perangkat yang ada (jika diperlukan). Dengan Hak Bebas "
                               "Royalti Noneksklusif ini Universitas Syiah Kuala berhak menyimpan, mengalihmedia/formatkan, "
                               "mengelola dalam bentuk pangkalan data (database), merawat, dan mempublikasikan karya "
                               "ilmiah/skripsi saya untuk kepentingan akademis selama tetap mencantumkan nama saya sebagai "
                               "penulis/pencipta dan sebagai pemilik Hak Cipta.",
                               "Demikian pernyataan ini saya buat dengan sebenarnya secara sadar tanpa paksaan dari pihak "
                               "manapun."],
                "place_date": "Dibuat di: Banda Aceh\nPada tanggal: {signed_date}", "closing_label": "Yang menyatakan,",
                "signer_name": "{author}", "signer_id": ""},
     "source_ref": {"page": 59, "quote": "Lampiran 6: Contoh Halaman Pernyataan Persetujuan Publikasi Skripsi"}},
    {"key": "abstract_id", "kind": "editable", "render_as": "abstract", "title": "ABSTRAK", "title_locked": True,
     "toc_title": "ABSTRAK", "required": True, "min": 1, "max": 1, "requires_metadata": ["keywords_id"],
     "params": {"keywords_field": "keywords_id", "keywords_label": "Kata kunci:"},
     "source_ref": {"page": 60, "quote": "Lampiran 7: Contoh Abstrak"}},
    {"key": "abstract_en", "kind": "editable", "render_as": "abstract", "title": "ABSTRACT", "title_locked": True,
     "toc_title": "ABSTRACT", "required": True, "min": 1, "max": 1, "requires_metadata": ["keywords_en"],
     "params": {"keywords_field": "keywords_en", "keywords_label": "Keyword:"},
     "source_ref": {"page": 61, "quote": "Keyword: Fluorosis, crystal hydroxyl apatite"}},
    *LISTS,
    BAB1,
    BAB2,
    BAB3,
    BAB4,
    chapter(5, "HASIL PENELITIAN", 31, "Bab 5 Hasil Penelitian menjelaskan hasil-hasil yang diperoleh"),
    chapter(6, "PEMBAHASAN", 32, "Bab 6 Pembahasan menjelaskan hasil proses analisis data"),
    chapter(7, "KESIMPULAN DAN SARAN", 32, "Bab 7 Kesimpulan dan Saran berisikan temuan penelitian",
            ["Kesimpulan", "Saran"]),
    BIBLIOGRAPHY,
    APPENDIX,
]

PROPOSAL = [
    title_page("PROPOSAL PENELITIAN", 53, "Lampiran 1: Contoh Halaman Sampul"),
    persetujuan("PROPOSAL PENELITIAN"),
    FOREWORD,
    *LISTS,
    BAB1,
    BAB2,
    BAB3,
    BAB4,
    {**BIBLIOGRAPHY, "source_ref": {"page": 16, "quote": "dalam bentuk proposal mulai dari Bab 1-4 dan daftar pustaka"}},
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
            "status": "draft", "is_dummy": False, "layout_pack": {"name": "basic", "version": "0.3.0"},
            "guideline": {"id": GUIDELINE, "title": FULL, "issued": "2026-01-01", "scope": "faculty"},
        },
        "rules": rules(),
        "structure": structure,
    }


OUTPUTS = {
    "tugas-akhir.json": template("FKG-USK-2026-SKRIPSI", f"Template Tugas Akhir - {FULL}", "undergraduate_thesis",
                                 TUGAS_AKHIR),
    "proposal-tugas-akhir.json": template("FKG-USK-2026-PROPOSAL", f"Template Tugas Akhir - {FULL}",
                                          "undergraduate_thesis_proposal", PROPOSAL),
}

SEED = Path(__file__).resolve().parents[2] / "apps" / "api" / "seed" / "fkg-usk-2026" / "guideline.json"
GUIDELINE_SEED = {
    "_note": "Dibangun oleh poc/scripts/build_fkg_template.py. Aturan diambil dari template di template-library agar provenance tunggal.",
    "university_code": "USK",
    "faculty_code": "FKG",
    "guideline": {
        "code": GUIDELINE, "title": FULL, "issuer": "Dekan Fakultas Kedokteran Gigi Universitas Syiah Kuala",
        "document_number": None, "issued_on": "2026-01-01", "effective_from": "2026-01-01",
        "page_count": 89, "printed_page_offset": 8, "status": "active",
        "notes": "Buku Panduan Penulisan Karya Ilmiah Program Studi Pendidikan Dokter Gigi FKG USK, revisi Januari 2026 "
                 "(Tahun Akademik 2026-2027). Halaman PDF = halaman tercetak + 8.",
    },
    "template_files": [f"template-library/{LIB.name}/{name}" for name in OUTPUTS],
    "extraction_method": "ai_assisted",
    "issues_decision": "Usulan sementara, belum diputuskan pemilik pedoman FKG.",
    "issues": ISSUES,
}

if __name__ == "__main__":
    SEED.parent.mkdir(parents=True, exist_ok=True)
    SEED.write_text(json.dumps(GUIDELINE_SEED, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    LIB.mkdir(parents=True, exist_ok=True)
    for name, snap in OUTPUTS.items():
        (LIB / name).write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{LIB / name} ({len(snap['rules'])} aturan, {len(snap['structure'])} bagian)")
    print(f"{SEED} ({len(ISSUES)} isu)")

    # Template Magister (Tesis) di folder yang sama
    add_magister(LIB / "tugas-akhir.json", SEED, issue_code="FKG-I7", official=False, pages=None)
