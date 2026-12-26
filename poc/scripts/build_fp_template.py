"""Bangun template draf Tugas Akhir Fakultas Pertanian USK: Diploma/Sarjana dan Magister dalam satu folder.

Sumber: Panduan_Penulisan_Tugas_Akhir_2021.pdf, "Panduan Penulisan Tugas Akhir Program Diploma, Sarjana, dan Magister
Fakultas Pertanian Universitas Syiah Kuala" (Syiah Kuala University Press, 2021; 56 hlm.). Satu panduan berlaku untuk
D3 (Tugas Akhir), S1 (Skripsi), dan S2 (Tesis) di semua prodi FP; formatnya sama, yang berbeda hanya jumlah pustaka
minimal dan sebutan karya. Nomor halaman = halaman FISIK PDF (halaman tercetak + 10). Kutipan disalin dari lapisan teks
PDF (termasuk salah ketik aslinya) agar lulus pemeriksaan kutipan otomatis.

Template (cakupan Fakultas Pertanian, prodi diambil dari data dokumen):
- tugas-akhir.json  Diploma/Sarjana; pilihan format "Jenjang" (Sarjana = SKRIPSI, Diploma = TUGAS AKHIR) dan
                    "Bidang penelitian" (eksakta, non eksakta: sistematika bab Lampiran 1/2 pedoman)
- tesis.json        Magister (TESIS); pilihan "Bidang penelitian"

Status semua aturan: `extracted` (belum diverifikasi approver, ADR-004). Nilai yang tidak diatur tegas atau belum
dapat dibentuk layout pack diberi catatan "ISU FP-I#" dan dicatat sebagai isu pedoman (apps/api/seed/fp-usk-2021).

Jalankan:  python poc/scripts/build_fp_template.py
"""

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "template-library" / "fakultas-pertanian"
SEED = ROOT / "apps" / "api" / "seed" / "fp-usk-2021" / "guideline.json"
GUIDELINE = "FP-USK"
FACULTY = "Fakultas Pertanian"
FULL = f"{FACULTY} - Universitas Syiah Kuala"
NBSP = "\u00a0"


def L(a, u):
    return {"amount": a, "unit": u}


# Kutipan yang dipakai berulang (halaman fisik PDF = tercetak + 10)
P15_COVER = "Ukuran semua tulisan pada cover luar dan dalam, lembar pengesahan, serta judul BAB"
P15_SPASI = "Spasi yang digunakan dalam pengetikan skripsi adalah 1,5 kecuali pada judul dan"
P15_SPASI1 = "keterangan tabel, keterangan gambar, isi tabel, dan daftar pustaka menggunakan 1 spasi."
P15_INDENT = "Baris kalimat pertama pada suatu paragraf dimulai pada jarak 1,25 cm dari batas kiri (1"
P15_NOGAP = "tab atau 7 ketukan) dan antar paragraf tidak terdapat spasi pemisah tambahan."
P15_HURUF = "Jenis huruf yang digunakan adalah Times New Roman dengan ukuran huruf (font size)"
P15_KET10 = "kecuali keterangan tabel dan keterangan gambar menggunakan ukuran huruf (font"
P15_ROMAWI = "Penomoran halaman sampul dalam menggunakan angka romawi kecil (i, ii, iii, iv, v, dan"
P15_ISI = "Penomoran dari halaman pertama bab pendahuluan hingga bab penutup menggunakan"
P15_KANAN = "angka 1, 2, 3 dan seterusnya. Penomoran halaman ditulis pada bagian atas di sebelah"
P15_BAB1 = "kanan. Namun, pada halaman pertama setiap bab, penomoran diletakkan pada bagian"
P15_BAB = "Penomoran bab menggunakan angka romawi besar  BAB I, BAB II dan seterusnya yang"
P15_SUB = "Penomoran sub bab dan sub sub bab menggunakan angka 1, 2 dan seterusnya, mengikuti"
P16_KAPITAL = "Penulisan judul sub bab di awal setiap kata menggunakan huruf kapital. Sedangkan"
P16_TINGKAT3 = "dengan huruf a, b, c, dan seterusnya."
P17_TABEL_SPASI = "Keseluruhan bagian tabel dibuat dengan jarak 1 spasi dan diletakkan rata kiri dan kanan"
P17_TABEL_JARAK = "Jarak keseluruhan bagian tabel dari paragraf di atas dan di bawahnya adalah 2 spasi."
P17_TABEL_ATAS = "Nomor dan judul tabel diletakkan di atas tabel, sedangkan keterangan diletakkkan di"
P17_NOMOR = "Nomor tabel tidak mengikuti penomoran bab namun bersifat berkelanjutan antar bab"
P17_TITIK = "Judul tabel bukan sebuah kalimat, sehingga tidak diakhiri dengan titik. Huruf kapital"
P18_CONTOH = "Tabel 2. Judul tabel menggambarkan isi tabel"
P18_GAMBAR = "Keseluruhan bagian gambar diletakkan dengan jarak 2 spasi dari paragraf di atas dan di"
P19_GAMBAR = "Judul gambar diletakkan di bawah gambar dengan posisi yang seimbang."
P20_HARVARD = "Penulisan sitasi mengikuti Style Harvard Anglia. Contoh penulisan sitasi di akhir kalimat:"
P20_AND = "untuk dua nama penulis (Jalma and Zachreini, 2016) dan untuk lebih dari dua nama"
P21_DP = "Penulisan daftar pustaka menggunakan Style Harvard Anglia."
P23_SISTEMATIKA = "Pada Fakultas Pertanian Universitas Syiah Kuala, sistimatika penulisan tugas akhir"
P27_SAMPUL = "JUDUL SKRIPSI DITULIS DENGAN FONT 12 TIMES NEW ROMAN: LOGO"
P29_PENGESAHAN = "LEMBAR PENGESAHAN"
P40_LAMPIRAN = "Lampiran 1. Judul Lampiran 1"

# rule_key: (nilai, halaman PDF, kutipan, catatan). Catatan "ISU FP-I#" = tidak diatur tegas / belum didukung.
RULES = {
    "document.language": ("indonesian", 16,
                          "Bahasa yang dipakai skripsi adalah bahasa Indonesia baku dengan gaya bahasa keilmuan", None),
    "page.paper_size": ("A4", 15, "berwarna putih dengan berat 80 g dan ukuran A4 (210 mm x 297 mm).", None),
    "page.orientation": ("portrait", 15, "berwarna putih dengan berat 80 g dan ukuran A4 (210 mm x 297 mm).",
                         "Lebar 210 mm × tinggi 297 mm = potret"),
    "page.margin_top": (L(3, "cm"), 15, "Batas atas (top margin)", "= 3,0 cm"),
    "page.margin_bottom": (L(2.5, "cm"), 15, "Batas bawah (bottom margin)", "= 2,5 cm"),
    "page.margin_left": (L(3, "cm"), 15, "Batas kiri (left margin)", "= 3,0 cm"),
    "page.margin_right": (L(2.5, "cm"), 15, "Batas kanan (right margin)", "= 2,5 cm"),
    "typography.font_family": ("TeX Gyre Termes", 15, P15_HURUF,
                               "Times New Roman diganti klon metrik bebas lisensi TeX Gyre Termes (ukuran huruf identik)"),
    "typography.font_size": (L(12, "pt"), 15, P15_HURUF, "Ukuran 12"),
    "typography.line_spacing": (1.5, 15, P15_SPASI, None),
    "paragraph.alignment": ("justify", 15, "Paragraf ditulis dalam bentuk rata kiri-kanan (justify alignment).", None),
    "paragraph.first_line_indent": (L(1.25, "cm"), 15, P15_INDENT, None),
    "paragraph.indent_after_heading": (True, 15, P15_INDENT,
                                       "ISU FP-I3: paragraf pertama setelah judul tidak disebut khusus; usulan tetap menjorok"),
    "paragraph.space_after": (L(0, "pt"), 15, P15_NOGAP, None),
    "heading.chapter.label_prefix": ("BAB", 15, P15_BAB, None),
    "heading.chapter.number_style": ("roman_upper", 15, P15_BAB, "Contoh: BAB I. PENDAHULUAN"),
    "heading.chapter.alignment": ("center", 34, "BAB I. PENDAHULUAN",
                                  "ISU FP-I2: perataan judul bab tidak disebut; usulan di tengah"),
    "heading.chapter.font_size": (L(12, "pt"), 15, P15_COVER, "size 12 bold"),
    "heading.chapter.uppercase": (True, 34, "BAB I. PENDAHULUAN", "Contoh judul bab ditulis kapital"),
    "heading.section.font_size": (L(12, "pt"), 15, P15_HURUF, None),
    "heading.section.uppercase": (False, 16, P16_KAPITAL, "Sub bab Huruf Awal Kapital, sub sub bab huruf kapital di awal"),
    "heading.section.number_format": ("decimal", 15, P15_SUB, "Contoh: 1.1, 1.1.1"),
    "heading.numbering_depth": (2, 15, P15_SUB,
                                "ISU FP-I2: sub bab tingkat ketiga ditulis a, b, c (belum didukung; sementara tidak bernomor)"),
    "heading.max_level": (3, 16, P16_TINGKAT3, None),
    "heading.appendix.label_prefix": ("Lampiran", 40, P40_LAMPIRAN, None),
    "heading.appendix.number_style": ("arabic", 40, P40_LAMPIRAN, None),
    "heading.appendix.alignment": ("left", 40, P40_LAMPIRAN, "ISU FP-I3: perataan judul lampiran tidak disebut; contoh rata kiri"),
    "spacing.chapter_number_to_title": (1, 15, P15_BAB,
                                        "ISU FP-I2: \"BAB I.\" disambung dengan judul pada satu baris; belum didukung, "
                                        "sementara judul di baris berikutnya berjarak 1 spasi"),
    "spacing.chapter_title_after": (2, 17, P17_TABEL_JARAK, "ISU FP-I3: jarak judul bab ke isi tidak disebut; usulan 2 spasi"),
    "spacing.section_before": (1.5, 15, P15_SPASI, "ISU FP-I3: jarak sebelum sub bab tidak disebut; usulan = jarak baris isi"),
    "spacing.section_after": (1.5, 15, P15_SPASI, "ISU FP-I3: jarak setelah sub bab tidak disebut; usulan = jarak baris isi"),
    "spacing.subsection_before": (1.5, 15, P15_SPASI, "ISU FP-I3: tidak disebut; usulan = jarak baris isi"),
    "spacing.subsection_after": (1.5, 15, P15_SPASI, "ISU FP-I3: tidak disebut; usulan = jarak baris isi"),
    "spacing.heading_multiline": (1, 15, P15_SPASI, "Judul memakai 1 spasi"),
    "spacing.float_before": (2, 17, P17_TABEL_JARAK, None),
    "spacing.float_after": (2, 18, P18_GAMBAR, None),
    "spacing.caption_multiline": (1, 15, P15_SPASI1, None),
    "spacing.table_content": (1, 17, P17_TABEL_SPASI, None),
    "spacing.abstract": (1, 31, "halaman A4, dengan spasi tunggal (1 spasi).", "Ringkasan maksimal 1 halaman A4"),
    "spacing.toc": (1, 15, P15_SPASI, "ISU FP-I3: spasi daftar isi tidak disebut; usulan 1 spasi seperti judul"),
    "spacing.toc_chapter_gap": (0, 9, "BAB I. PENDAHULUAN", "ISU FP-I3: dari daftar isi pedoman; tanpa baris kosong antarbab"),
    "spacing.quote": (1, 20, "dituliskan diantara 2 tanda petik ganda dengan 1 spasi, serta dipisahkan dari paragraf", None),
    "spacing.bibliography": (1, 21, "Menggunakan spasi tunggal (1 spasi).", None),
    "pagination.front_matter_style": ("roman_lower", 15, P15_ROMAWI, None),
    "pagination.front_matter_position": ("bottom_center", 15, "diletakkan pada bagian tengah bawah halaman.", None),
    "pagination.main_matter_style": ("arabic", 15, P15_ISI, None),
    "pagination.main_matter_position": ("top_right", 15, P15_KANAN, None),
    "pagination.chapter_page_position": ("bottom_center", 15, P15_BAB1, "Halaman pertama setiap bab: tengah bawah"),
    "pagination.footer_distance": (L(1.5, "cm"), 15, P15_ROMAWI, "ISU FP-I3: jarak nomor halaman tidak disebut; usulan 1,5 cm"),
    "caption.figure.label": ("Gambar", 19, P19_GAMBAR, None),
    "caption.figure.position": ("below", 19, P19_GAMBAR, None),
    "caption.table.label": ("Tabel", 17, P17_TABEL_ATAS, None),
    "caption.table.position": ("above", 17, P17_TABEL_ATAS, None),
    "caption.label_separator": ("period", 18, P18_CONTOH, "Contoh \"Tabel 2. Judul …\""),
    "caption.label_bold": (False, 18, P18_CONTOH, "ISU FP-I3: huruf tebal label tidak disebut; contoh tidak tebal"),
    "caption.single_line_center": (False, 19, P19_GAMBAR,
                                   "ISU FP-I3: judul gambar di tengah (\"seimbang\"), judul tabel rata kiri; layout pack "
                                   "memakai satu aturan untuk keduanya, sementara rata kiri"),
    "caption.multiline_hang": (True, 19, "Gambar 1. Pengaruh Sumbu X terhadap Sumbu Y pada uji lanjut DNMRT0,01 (nilai yang",
                               "Contoh: baris kedua judul menjorok sejajar teks judul"),
    "caption.font_size": (L(10, "pt"), 15, P15_KET10, "Keterangan tabel dan gambar 10 pt"),
    "table.note_font_size": (L(10, "pt"), 15, P15_KET10, None),
    "numbering.float_scope": ("continuous", 17, P17_NOMOR, "Tabel 1, Tabel 2, … (tidak memakai nomor bab)"),
    "equation.alignment": ("center", 15, P15_SPASI, "ISU FP-I3: penulisan persamaan tidak diatur; usulan di tengah"),
    "equation.indent": (L(0, "cm"), 15, P15_SPASI, "ISU FP-I3: penulisan persamaan tidak diatur"),
    "equation.numbering_required": (True, 15, P15_SPASI, "ISU FP-I3: penulisan persamaan tidak diatur; usulan bernomor"),
    "lists.toc_title": ("DAFTAR ISI", 33, "Daftar isi ditampilkan secara otomatis hingga level Heading 3.", None),
    "lists.lof_title": ("DAFTAR GAMBAR", 23, "DAFTAR GAMBAR", None),
    "lists.lot_title": ("DAFTAR TABEL", 23, "DAFTAR TABEL", None),
    "lists.lol_title": ("DAFTAR LAMPIRAN", 23, "DAFTAR LAMPIRAN", None),
    "lists.toc_chapter_page_numbers": (True, 9, "BAB I. PENDAHULUAN", "Dari daftar isi pedoman: baris BAB diberi nomor halaman"),
    "citation.style": ("authoryear", 20, P20_HARVARD, "ISU FP-I4: Harvard Anglia didekati dengan gaya nama-tahun"),
    "citation.language": ("english", 20, "menggunakan and untuk nama penulis lebih dari satu.",
                          "\"and\" dan \"et al.\" juga untuk artikel berbahasa selain Inggris"),
    "citation.parenthetical_conjunction": ("and", 20, P20_AND, None),
    "bibliography.title": ("DAFTAR PUSTAKA", 39, "Daftar Pustaka diletakkan setelah Simpulan dan Saran. Nomor halaman pada Daftar", None),
    "bibliography.hanging_indent": (L(1.25, "cm"), 21, P21_DP, "ISU FP-I4: indentasi gantung tidak disebut; usulan 1,25 cm (= 1 tab)"),
    "cover.title_font_size": (L(12, "pt"), 15, P15_COVER, "size 12 bold"),
    "cover.doctype_font_size": (L(12, "pt"), 15, P15_COVER, None),
    "cover.purpose_font_size": (L(12, "pt"), 15, P15_COVER, None),
    "cover.name_font_size": (L(12, "pt"), 15, P15_COVER, None),
    "cover.footer_font_size": (L(12, "pt"), 15, P15_COVER, None),
    "cover.title_top_space": (1, 27, P27_SAMPUL, "ISU FP-I1: jarak tidak disebut; usulan dari contoh"),
    "cover.block_gap": (2, 27, P27_SAMPUL, "ISU FP-I1: jarak antarblok sampul tidak disebut; usulan dari contoh"),
    "approval.heading_font_size": (L(12, "pt"), 15, P15_COVER, None),
    "approval.title_font_size": (L(12, "pt"), 15, P15_COVER, None),
    "approval.by_font_size": (L(12, "pt"), 15, P15_COVER, None),
    "approval.identity_indent": (L(0, "cm"), 29, P29_PENGESAHAN, "Contoh: identitas mulai dari margin kiri"),
}

ISSUES = [
    {"code": "FP-I1", "pages": [1, 2, 27, 28], "location": "sampul & Lampiran 1 (PDF 1, 2, 27, 28)",
     "description": "Pedoman terbit 2021; belum dipastikan masih berlaku. Contoh sampul: logo USK tinggi 4,31 cm × lebar "
                    "4,49 cm di bawah judul, sampul luar tanpa kalimat tujuan sedangkan sampul dalam memuatnya; urutan "
                    "sampul layout pack (judul, jenis, tujuan, oleh, nama, logo, institusi) berbeda dari contoh, dan "
                    "jarak antarblok tidak disebut",
     "proposed_resolution": "Pakai sementara; satu halaman judul (= sampul dalam) dengan logo lebar 4,49 cm. Sampul luar "
                            "dicetak dari halaman judul tanpa kalimat tujuan"},
    {"code": "FP-I2", "pages": [15, 16, 34], "location": "hlm. 5-6 & 24 (PDF 15, 16 & 34)",
     "description": "Belum dapat dibentuk layout pack: \"BAB I.\" disambung dengan judul bab pada satu baris (\"BAB I. "
                    "PENDAHULUAN\"), sub bab tingkat ketiga bernomor huruf a, b, c; perataan judul bab tidak disebut",
     "proposed_resolution": "Sementara nomor bab dan judul di dua baris di tengah, sub bab bernomor sampai 1.1.1, tingkat "
                            "ketiga tanpa nomor. Butuh fitur layout pack baru"},
    {"code": "FP-I3", "pages": [15, 17, 18, 19], "location": "hlm. 5-9 (PDF 15-19)",
     "description": "Tidak diatur tegas: jarak sebelum/sesudah judul bab dan sub bab, spasi daftar isi, jarak nomor "
                    "halaman, huruf tebal label keterangan, penulisan persamaan. Judul gambar di tengah sedangkan judul "
                    "tabel rata kiri (layout pack memakai satu aturan perataan)",
     "proposed_resolution": "Jarak = jarak baris isi (1,5 spasi), judul bab ke isi 2 spasi, daftar isi 1 spasi, label "
                            "tidak tebal, judul tabel dan gambar rata kiri; cocokkan dengan contoh tugas akhir yang diterima"},
    {"code": "FP-I4", "pages": [20, 21, 22], "location": "hlm. 10-12 (PDF 20-22)",
     "description": "Gaya Harvard Anglia (mis. \"pp.\", \"[online] Available at: <URL> [Accessed …]\", tahun setelah nama "
                    "dipisah koma) didekati gaya nama-tahun bawaan; indentasi gantung daftar pustaka tidak disebut. "
                    "Pustaka minimal: D3 10 sumber (30% primer), S1 20 (50%), S2 30 (70%), mutakhir 10 tahun terakhir; "
                    "similarity maksimal 30%",
     "proposed_resolution": "Sementara gaya nama-tahun dengan \"and\" dan \"et al.\", indentasi 1,25 cm; jumlah pustaka "
                            "dan similarity diperiksa pembimbing"},
    {"code": "FP-I5", "pages": [30, 31, 32, 41], "location": "Lampiran 1 (PDF 30-32 & 41)",
     "description": "Halaman yang belum didukung penuh: meterai Rp 10.000 pada pernyataan bebas plagiat, paragraf identitas "
                    "di awal Ringkasan (\"Nama Mahasiswa. NPM. Judul …, dibimbing oleh …\"), tanda tangan penulis pada "
                    "Prakata, foto diri pada Biodata",
     "proposed_resolution": "Meterai ditempel saat cetak; paragraf identitas ditulis mahasiswa di awal Ringkasan; nama "
                            "penulis di akhir Prakata ditulis mahasiswa; foto disisipkan sebagai gambar di Biodata"},
    {"code": "FP-I6", "pages": [11, 23, 25, 28], "location": "hlm. 1, 13, 15 & Lampiran 1 (PDF 11, 23, 25 & 28)",
     "description": "Satu pedoman untuk D3 (Tugas Akhir), S1 (Skripsi), dan S2 (Tesis); contoh hanya untuk skripsi. Sebutan "
                    "\"TUGAS AKHIR\" (D3) dan \"TESIS\" (S2) serta \"Gelar Ahli Madya/Magister\" pada sampul disesuaikan "
                    "dari contoh skripsi. Sistematika bab dibedakan untuk penelitian non eksakta (Lampiran 1) dan eksakta "
                    "(Lampiran 2)",
     "proposed_resolution": "Template Diploma/Sarjana dengan pilihan Jenjang (Sarjana/Diploma) dan Bidang penelitian "
                            "(eksakta/non eksakta); template Magister dengan pilihan Bidang penelitian"},
]

INSTITUTION = ["PROGRAM STUDI {study_program}", "FAKULTAS PERTANIAN UNIVERSITAS SYIAH KUALA", "DARUSSALAM – BANDA ACEH",
               "{year}"]


def title_page(doc_type: str) -> dict:
    return {"key": "title_page", "kind": "generated", "source": "title_page", "required": True,
            "toc_title": None, "hide_page_number": True,
            "requires_metadata": ["title", "author", "student_id", "degree", "study_program", "year"],
            "params": {"doc_type": doc_type,
                       "purpose": "Sebagai salah satu syarat untuk memperoleh\nGelar {degree}\n"
                                  "Pada Program Studi {study_program}\nFakultas Pertanian – Universitas Syiah Kuala",
                       "by_label": "OLEH", "logo_asset": "logo", "logo_width": "4.49cm",
                       "institution_lines": INSTITUTION},
            "source_ref": {"page": 28, "quote": "Sebagai salah satu syarat untuk memperoleh"}}


APPROVAL = {"key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
            "toc_title": "LEMBAR PENGESAHAN",
            "requires_metadata": ["title", "title_en", "author", "student_id", "study_program", "supervisors.0.name",
                                  "program_coordinator.name"],
            "params": {"heading": "LEMBAR PENGESAHAN", "by_label": "",
                       "identity": ["Nama Mahasiswa|{author}", "Nomor Pokok Mahasiswa|{student_id}",
                                    "Program Studi|{study_program}", "Judul Penelitian|{title}",
                                    "Research title|{title_en}"],
                       "approve_label": "Menyetujui,\nKomisi Pembimbing",
                       "signatures_1": ["Pembimbing Utama,|{supervisors.0.name}|NIP. {supervisors.0.nip}",
                                        "Pembimbing Anggota,|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
                       "acknowledge_label": "Mengetahui,",
                       "signatures_2": ["Koordinator Program Studi,|{program_coordinator.name}|NIP. {program_coordinator.nip}"],
                       "footer": ["Tanggal lulus : {passed_date}"], "line_spacing": "1"},
            "source_ref": {"page": 29, "quote": P29_PENGESAHAN}}


def plagiarism(work: str) -> dict:
    return {"key": "plagiarism_statement", "kind": "generated", "source": "statement", "required": True,
            "title": "LEMBAR PERNYATAAN BEBAS PLAGIAT", "toc_title": "LEMBAR PERNYATAAN BEBAS PLAGIAT",
            "requires_metadata": ["author", "birth_place_date", "student_id", "study_program", "title"],
            "params": {"intro": "Saya yang bertanda tangan dibawah ini :",
                       "identity": ["Nama|{author}", "Tempat/Tanggal Lahir|{birth_place_date}",
                                    "Nomor Pokok Mahasiswa|{student_id}", "Program Studi|{study_program}",
                                    "Judul Penelitian|{title}"],
                       "identity_line_spacing": "1",
                       "paragraphs": [f"Dengan penuh kesadaran saya telah memahami sebaik baiknya dan menyatakan bahwa "
                                      f"karya ilmiah {work} ini bebas plagiat. Apabila dikemudian hari terbukti adanya "
                                      "indikasi plagiat dalam karya ilmiah ini, maka saya bersedia menerima sanksi "
                                      "sesuai peraturan Menteri Pendidikan Nasional Indonesia Nomor 17 Tahun 2010 dan "
                                      "Peraturan Perundang-undangan yang berlaku."],
                       "place_date": "Banda Aceh, {signed_date}", "closing_label": "Yang membuat pernyataan",
                       "signer_name": "({author})", "signer_id": ""},
            "source_ref": {"page": 30, "quote": "LEMBAR PERNYATAAN BEBAS PLAGIAT"}}


def chapter(n: int, title: str, page: int, quote: str, headings: list[str] | None = None) -> dict:
    item = {"key": f"chapter_{n}", "kind": "editable", "render_as": "chapter", "title": title, "title_locked": True,
            "required": True, "min": 1, "max": 1}
    if headings:
        item["default_headings"] = headings
    item["source_ref"] = {"page": page, "quote": quote}
    return item


# Sistematika bab: eksakta (Lampiran 2, PDF 49-53) dan non eksakta (Lampiran 1, PDF 34-38)
BAB_EKSAKTA = [
    chapter(1, "PENDAHULUAN", 49, "BAB I. PENDAHULUAN",
            ["Latar Belakang", "Perumusan Masalah", "Tujuan Penelitian", "Kegunaan Penelitian", "Hipotesis Penelitian"]),
    chapter(2, "TINJAUAN PUSTAKA", 50, "BAB II. TINJAUAN PUSTAKA"),
    chapter(3, "METODE PENELITIAN", 51, "BAB III. METODE PENELITIAN",
            ["Tempat dan Waktu Penelitian", "Alat dan Bahan", "Rancangan Penelitian", "Prosedur Penelitian",
             "Analisis Data"]),
    chapter(4, "HASIL DAN PEMBAHASAN", 52, "BAB IV. HASIL DAN PEMBAHASAN"),
    chapter(5, "SIMPULAN DAN SARAN", 53, "BAB V. SIMPULAN DAN SARAN", ["Simpulan", "Saran"]),
]
BAB_NON_EKSAKTA = [
    chapter(1, "PENDAHULUAN", 34, "BAB I. PENDAHULUAN",
            ["Latar Belakang", "Perumusan Masalah", "Tujuan Penelitian", "Kegunaan Penelitian"]),
    chapter(2, "TINJAUAN PUSTAKA", 35, "BAB II. TINJAUAN PUSTAKA",
            ["Landasan Teori", "Penelitian Terdahulu", "Kerangka Pemikiran", "Hipotesis Penelitian"]),
    chapter(3, "METODE PENELITIAN", 36, "BAB III. METODE PENELITIAN",
            ["Tempat dan Waktu Penelitian", "Objek dan Ruang Lingkup Penelitian", "Populasi dan Sampel",
             "Metode dan Pengumpulan Data", "Konsep dan Batasan Variabel", "Metode Analisis Data"]),
    chapter(4, "HASIL DAN PEMBAHASAN", 37, "BAB IV. HASIL DAN PEMBAHASAN"),
    chapter(5, "SIMPULAN DAN SARAN", 38, "BAB V. SIMPULAN DAN SARAN", ["Simpulan", "Saran"]),
]


def structure(doc_type: str, work: str, chapters: list[dict]) -> list[dict]:
    return [
        title_page(doc_type),
        APPROVAL,
        plagiarism(work),
        {"key": "abstract_id", "kind": "editable", "render_as": "abstract", "title": "RINGKASAN", "title_locked": True,
         "toc_title": "RINGKASAN", "required": True, "min": 1, "max": 1,
         "source_ref": {"page": 31, "quote": "Ringkasan berisi uraian lengkap tetapi ringkas, tentang latar belakang, tujuan penelitian,"}},
        {"key": "foreword", "kind": "editable", "render_as": "unnumbered_chapter", "title": "PRAKATA", "title_locked": True,
         "toc_title": "PRAKATA", "required": True, "min": 1, "max": 1,
         "source_ref": {"page": 32, "quote": "Prakata terdiri atas tigra paragraf."}},
        {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "DAFTAR ISI"},
        {"key": "lot", "kind": "generated", "source": "list_of_tables", "toc_title": "DAFTAR TABEL", "min_items": 1},
        {"key": "lof", "kind": "generated", "source": "list_of_figures", "toc_title": "DAFTAR GAMBAR", "min_items": 1},
        {"key": "loa", "kind": "generated", "source": "list_of_appendices", "toc_title": "DAFTAR LAMPIRAN", "min_items": 1},
        *copy.deepcopy(chapters),
        {"key": "bibliography", "kind": "generated", "source": "bibliography", "required": True,
         "toc_title": "DAFTAR PUSTAKA", "source_ref": {"page": 39, "quote": "mengikuti format cara penulisan yang"}},
        {"key": "appendix", "kind": "editable", "render_as": "appendix", "toc_title": "LAMPIRAN", "repeatable": True,
         "min": 0, "max": None, "source_ref": {"page": 40, "quote": "Lampiran-lampiran diletakkan setelah daftar pustaka."}},
        {"key": "biodata", "kind": "editable", "render_as": "unnumbered_chapter", "title": "BIODATA", "title_locked": True,
         "toc_title": "BIODATA", "required": True, "min": 1, "max": 1,
         "source_ref": {"page": 41, "quote": "Biodata diletakkan setelah lampiran-lampiran yang berisikan identitas"}},
    ]


def rules() -> dict:
    out = {}
    for i, (key, (value, page, quote, note)) in enumerate(sorted(RULES.items()), start=1):
        out[key] = {"value": value, "status": "extracted",
                    "source": {"guideline_rule_id": f"{GUIDELINE}-R{i:03d}", "page": page, "quote": quote,
                               "inherited_from": None, "note": note}}
    return out


def bidang_option(doc_type: str, work: str) -> dict:
    return {"key": "bidang_penelitian", "label": "Bidang penelitian", "default": "eksakta",
            "help": "Menentukan subjudul bawaan Bab I-V (pedoman Lampiran 1 dan 2).",
            "choices": [{"value": "eksakta", "label": "Eksakta", "help": "Sistematika Lampiran 2 pedoman"},
                        {"value": "non_eksakta", "label": "Non eksakta", "help": "Sistematika Lampiran 1 pedoman",
                         "structure": structure(doc_type, work, BAB_NON_EKSAKTA)}]}


def template(code: str, name: str, document_type: str, doc_type: str, work: str, options: list[dict]) -> dict:
    return {
        "schema_version": "1.0.0",
        "template": {
            "code": code, "name": name, "university": "Universitas Syiah Kuala", "faculty": FACULTY,
            "study_program": None, "document_type": document_type, "variant": None, "version": "0.1.0",
            "status": "draft", "is_dummy": False, "layout_pack": {"name": "basic", "version": "0.3.0"},
            "guideline": {"id": GUIDELINE, "title": FULL, "issued": "2021-01-01", "scope": "faculty"},
        },
        "rules": rules(),
        "structure": structure(doc_type, work, BAB_EKSAKTA),
        "options": options,
    }


# Diploma/Sarjana: "Bidang penelitian" lebih dulu (mengganti susunan bagian), lalu "Jenjang" (mengganti teks sampul dan
# pernyataan pada susunan itu).
JENJANG = {"key": "jenjang", "label": "Jenjang", "default": "sarjana",
           "help": "Sebutan karya pada sampul dan pernyataan: Skripsi (S1) atau Tugas Akhir (D3).",
           "choices": [{"value": "sarjana", "label": "Sarjana (S1) - Skripsi"},
                       {"value": "diploma", "label": "Diploma (D3) - Tugas Akhir",
                        "params": {"title_page": {"doc_type": "TUGAS AKHIR"},
                                   "plagiarism_statement": {"paragraphs": plagiarism("tugas akhir")["params"]["paragraphs"]}}}]}

OUTPUTS = {
    "tugas-akhir.json": template("FP-USK-2021-TA", f"Template Tugas Akhir - {FULL}", "undergraduate_thesis",
                                 "SKRIPSI", "skripsi", [bidang_option("SKRIPSI", "skripsi"), JENJANG]),
    "tesis.json": template("FP-USK-2021-TESIS", f"Template Tugas Akhir Magister - {FULL}", "masters_thesis",
                           "TESIS", "tesis", [bidang_option("TESIS", "tesis")]),
}

GUIDELINE_SEED = {
    "_note": "Dibangun oleh poc/scripts/build_fp_template.py. Aturan diambil dari template di template-library agar provenance tunggal.",
    "university_code": "USK",
    "faculty_code": "FP",
    "guideline": {
        "code": GUIDELINE, "title": FULL, "issuer": "Fakultas Pertanian Universitas Syiah Kuala (Syiah Kuala University Press)",
        "document_number": None, "issued_on": "2021-01-01", "effective_from": "2021-01-01",
        "page_count": 56, "printed_page_offset": 10, "status": "active",
        "notes": "Panduan Penulisan Tugas Akhir Program Diploma, Sarjana, dan Magister Fakultas Pertanian Universitas "
                 "Syiah Kuala (2021; tanggal tidak tercantum, issued_on memakai 1 Januari 2021). Halaman PDF = halaman "
                 "tercetak + 10.",
    },
    "template_files": [f"template-library/{LIB.name}/{name}" for name in OUTPUTS],
    "extraction_method": "ai_assisted",
    "issues_decision": "Usulan sementara, belum diputuskan pemilik pedoman Fakultas Pertanian.",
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
