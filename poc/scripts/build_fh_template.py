"""Bangun template draf Tugas Akhir Fakultas Hukum USK dari Panduan Tugas Akhir Program Studi Hukum 2018-2023.

Sumber: Buku-Panduan-Tugas-Akhir.pdf (Panduan Tugas Akhir Program Studi Hukum Fakultas Hukum Universitas Syiah
Kuala Tahun 2018-2023, ditetapkan dengan Keputusan Dekan Fakultas Hukum, Juli 2018; 93 hlm.). Nomor halaman =
halaman FISIK PDF (halaman tercetak + 6), sehingga penampil PDF di menu Pedoman langsung membuka halaman yang benar.
Kutipan disalin persis dari teks PDF (termasuk salah ketik aslinya, mis. "Time New Roman", "dengn") agar lulus
pemeriksaan kutipan otomatis.

Pedoman FH mengenal tiga bentuk Tugas Akhir (Skripsi, Memorandum Hukum, Studi Kasus) dan Usulan Penelitian (UP)
sebelum Seminar UP. Template yang dibuat (prodi Ilmu Hukum, satu-satunya prodi S1 FH):
  - Skripsi, Memorandum Hukum, Studi Kasus (document_type undergraduate_thesis; variant membedakan bentuknya)
  - Usulan Penelitian Skripsi, Model I Yuridis Normatif (undergraduate_thesis_proposal)
Ditambah template umum FH (Tugas Akhir dan Proposal Tugas Akhir, cakupan fakultas) untuk prodi lain; template umum
dapat dijadikan induk template prodi turunan untuk menambahkan ketentuan khusus prodi.

Status semua aturan: `extracted` (belum diverifikasi approver, ADR-004): template TIDAK dapat diterbitkan sampai
setiap aturan disetujui. Nilai yang tidak diatur tegas, bertentangan di dalam pedoman, atau belum dapat dibentuk
layout pack diberi catatan "ISU FH-I#" dan dicatat sebagai isu pedoman (apps/api/seed/fh-usk-2018/guideline.json).

Jalankan:  python poc/scripts/build_fh_template.py
Output:    template-library/fakultas-hukum/{skripsi,memorandum-hukum,studi-kasus,usulan-penelitian-skripsi}-ilmu-hukum.json
            dan template-library/fakultas-hukum/{tugas-akhir,proposal-tugas-akhir}.json (template umum)
"""

import json
from pathlib import Path

from magister import add_magister

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "template-library" / "fakultas-hukum"
GUIDELINE = "FH-USK"
FACULTY = "Fakultas Hukum"
FULL = f"{FACULTY} - Universitas Syiah Kuala"
PRODI = "Ilmu Hukum"


def L(a, u):
    return {"amount": a, "unit": u}


# "Lima ketukan" mesin ketik (pica, 10 ketukan per inci) = 0,5 inci = 1,27 cm.
KETUKAN_5 = L(1.27, "cm")

# Kutipan yang dipakai berulang (halaman fisik PDF)
P49_ISI = "Seluruh isi bagian tulisan Tugas Akhir diketik menggunakan huruf Time New roman font 12"
P49_TABEL = "spasi ganda (double) kecuali untuk tabel"
P50_SPASI = "Jarak penulisan antar baris isi Tugas Akhir menggunakan ukuran 2 (dua) spasi"
P50_BAB = "Judul bab Tugas Akhir ditulis dalam huruf kapital dan tebal (bold)"
P50_SUBBAB = "Judul Sub bab Tugas Akhir ditulis kapital di awal kalimat"
P51_ALINEA = "Tiap alinea teks isi naskah diketik menjorok ke dalam (ke kanan) sejauh lima ketukan"
P51_SUB_AFTER = "Jarak antara tajuk Sub Bab (Judul BAB) dengan baris pertama teks isi naskah adalah 2 (dua) spasi"
P51_SUB_BEFORE = "Jarak antara baris akhir teks dengn tajuk sub berikutnya adalah 4 (empat) spasi"
P51_FLOAT = "Jarak antara teks dengan tabel, gambar, grafik atau diagram adalah 3 (tiga) spasi"
P51_NOMOR = "Penomoran Bab dan sub-sub bab dapat dilakukan dengan mengacu pada ketentuan sebagai berikut"
P53_HAL = "Nomor halaman diketik pada pias (marjin) atas sebelah kanan"
P73_TABEL = "Tabel dimaksudkan untuk menyajikan data dan informasi dalam bentuk yang lebih ringkas"
P87_DOCTYPE = "SKRIPSI/MEMORANDUM HUKUM/STUDI KASUS (Time New Roman 14, huruf kapital)"

# rule_key: (nilai, halaman PDF, kutipan, catatan). Catatan "ISU FH-I#" = lihat ISSUES; nilai usulan sementara.
RULES = {
    "document.language": ("indonesian", 20, "Bahasa Indonesia yang dipergunakan dalam menulis Tugas Akhir", None),
    "page.paper_size": ("A4", 48, "HVS putih 80 gram ukuran A4 (21 X 29,7 cm)", None),
    "page.orientation": ("portrait", 48, "HVS putih 80 gram ukuran A4 (21 X 29,7 cm)", "Lebar 21 cm × tinggi 29,7 cm = potret"),
    "page.margin_top": (L(4, "cm"), 49, "Pias (margin) atas : 4 cm dari tepi kertas", None),
    "page.margin_bottom": (L(3, "cm"), 49, "Pias (margin) bawah : 3 cm dari tepi kertas", None),
    "page.margin_left": (L(4, "cm"), 49, "Pias (margin) kiri : 4 cm dari tepi kertas", None),
    "page.margin_right": (L(3, "cm"), 49, "Pias (margin) kanan : 3 cm dari tepi kertas", None),
    "typography.font_family": ("TeX Gyre Termes", 49, "dalam penulisan Tugas Akhir adalah Times New Roman",
                               "Times New Roman diganti klon metrik bebas lisensi TeX Gyre Termes (ukuran huruf identik)"),
    "typography.font_size": (L(12, "pt"), 49, P49_ISI, None),
    "typography.line_spacing": (2, 50, P50_SPASI, None),
    "paragraph.alignment": ("justify", 49, P49_ISI, "ISU FH-I5: perataan paragraf tidak disebut; usulan rata kiri-kanan"),
    "paragraph.first_line_indent": (KETUKAN_5, 51, P51_ALINEA, "Lima ketukan mesin ketik (pica) = 0,5 inci = 1,27 cm"),
    "paragraph.indent_after_heading": (True, 51, P51_ALINEA, "Tiap alinea menjorok, termasuk alinea pertama setelah judul"),
    "paragraph.space_after": (L(0, "pt"), 51, "jarak antara alinea adalah 2 (dua) spasi",
                              "Jarak antaralinea 2 spasi = jarak baris isi; tidak ada ruang tambahan"),
    "heading.chapter.label_prefix": ("BAB", 39, "BAB I. PENDAHULUAN", None),
    "heading.chapter.number_style": ("roman_upper", 51, "ketentuan sebagai berikut : BAB I.",
                                     "ISU FH-I3: pedoman menulis \"BAB I.\" (dengan titik); layout pack mencetak \"BAB I\""),
    "heading.chapter.alignment": ("center", 66, "ditempatkan di tengah-",
                                  "ISU FH-I5: perataan judul bab tidak disebut; usulan di tengah seperti judul DAFTAR PUSTAKA"),
    "heading.chapter.font_size": (L(12, "pt"), 49, "Tulisan lainnya diketik Time New Roman font 12 dan tebal (bold)",
                                  "ISU FH-I5: ukuran judul bab tidak disebut; usulan 12 pt tebal seperti \"tulisan lainnya\""),
    "heading.chapter.uppercase": (True, 50, P50_BAB, None),
    "heading.section.font_size": (L(12, "pt"), 49, P49_ISI, None),
    "heading.section.uppercase": (False, 50, P50_SUBBAB, "Sub bab ditulis Huruf Awal Kapital (Title Case), tebal"),
    "heading.numbering_depth": (3, 51, P51_NOMOR, "Sub bab bernomor A. / 1. / a. (tiga tingkat)"),
    "heading.section.number_format": ("alpha_outline", 51, P51_NOMOR,
                                      "A. / 1. / a.; tingkat 1). / a). / (a) ditulis sebagai daftar bernomor"),
    "heading.max_level": (3, 51, P51_NOMOR, "Tingkat A., 1., a. menjadi judul; 1)., a)., (a) ditulis sebagai daftar bernomor"),
    "heading.appendix.label_prefix": ("Lampiran", 73, "setiap lampiran diberi nomor urut dengan angka Arab", None),
    "heading.appendix.number_style": ("arabic", 73, "setiap lampiran diberi nomor urut dengan angka Arab", None),
    "heading.appendix.alignment": ("left", 73, "ditulis di sudut kiri atas dalam lembaran", None),
    "spacing.chapter_number_to_title": (2, 50, "Jarak antar penunjuk BAB (misalnya BAB I) dengan tajuk bab", None),
    "spacing.chapter_title_after": (4, 51, "antara tajuk BAB dengan tajuk sub bab adalah 4 (empat) spasi", None),
    "spacing.section_before": (4, 51, P51_SUB_BEFORE, None),
    "spacing.section_after": (2, 51, P51_SUB_AFTER, None),
    "spacing.subsection_before": (4, 51, P51_SUB_BEFORE, "Tajuk sub berikutnya berlaku juga untuk sub-sub bab"),
    "spacing.subsection_after": (2, 51, P51_SUB_AFTER, "Disamakan dengan tajuk sub bab"),
    "spacing.heading_multiline": (1, 50, P50_SUBBAB, "ISU FH-I5: judul lebih dari satu baris tidak diatur; usulan 1 spasi"),
    "spacing.float_before": (3, 51, P51_FLOAT, None),
    "spacing.float_after": (3, 51, P51_FLOAT, None),
    "spacing.caption_multiline": (1, 49, P49_TABEL, "Tabel, grafik, ilustrasi \"bervariasi satu sampai dua spasi\"; dipilih 1 spasi"),
    "spacing.table_content": (1, 49, P49_TABEL, "Tabel, grafik, ilustrasi \"bervariasi satu sampai dua spasi\"; dipilih 1 spasi"),
    "spacing.abstract": (1, 51, "Penulisan abstrak menggunakan ukuran 1 (satu) spasi", None),
    "spacing.toc": (1, 5, "DAFTAR ISI", "ISU FH-I5: spasi daftar isi tidak diatur; usulan 1 spasi"),
    "spacing.toc_chapter_gap": (0, 5, "DAFTAR ISI", "ISU FH-I5: tidak diatur; usulan tanpa baris kosong antarbab"),
    "spacing.quote": (1, 54, "Kutipan yang panjangnya 5 (lima) baris atau lebih diketik dengan satu jarak satuan baris", None),
    "spacing.bibliography": (1, 68, "dengan jarak 1 (satu) spasi/ single", None),
    "spacing.bibliography_entry_gap": (2, 68, "dengan baris yang berikutnya diketik dua spasi",
                                       "Jarak baris akhir satu sumber ke baris berikutnya dua spasi"),
    "pagination.front_matter_style": ("roman_lower", 52, "menggunakan angka Romawi kecil (misalnya i, ii, dst)", None),
    "pagination.front_matter_position": ("top_right", 53, P53_HAL, None),
    "pagination.main_matter_style": ("arabic", 53, "menggunakan angka Arab (1,2 dst)", None),
    "pagination.main_matter_position": ("top_right", 53, "diletakkan pada pias (marjin) atas sebelah kanan", None),
    "pagination.chapter_page_position": ("bottom_center", 53, "diketik pada pias (marjin) bawah persis di tengah",
                                         "Halaman bertajuk BAB I sampai BAB V, juga DAFTAR PUSTAKA sampai RIWAYAT HIDUP "
                                         "(hlm. 48 = PDF 54)"),
    "pagination.footer_distance": (L(1.5, "cm"), 53, "persis di tengah- tengah dengan jarak tiga spasi dari pias",
                                   "Tiga spasi (±1,5 cm) di bawah teks; dihitung dari tepi bawah kertas = 1,5 cm"),
    "caption.figure.label": ("Gambar", 73, "Gambar juga merupakan jenis penyajian",
                             "ISU FH-I5: format keterangan gambar tidak diatur; usulan \"Gambar\""),
    "caption.figure.position": ("below", 73, "Gambar juga merupakan jenis penyajian", "ISU FH-I5: usulan keterangan di bawah gambar"),
    "caption.table.label": ("Tabel", 73, P73_TABEL, "ISU FH-I5: format judul tabel tidak diatur; usulan \"Tabel\""),
    "caption.table.position": ("above", 73, P73_TABEL, "ISU FH-I5: usulan judul di atas tabel"),
    "caption.label_separator": ("period", 73, P73_TABEL, "ISU FH-I5: usulan \"Tabel 3.1. Judul\""),
    "caption.label_bold": (True, 73, P73_TABEL, "ISU FH-I5: usulan label tebal"),
    "caption.single_line_center": (True, 73, P73_TABEL, "ISU FH-I5: usulan keterangan satu baris di tengah"),
    "caption.multiline_hang": (True, 73, P73_TABEL, "ISU FH-I5: usulan baris kedua menggantung di bawah judul"),
    "table.note_font_size": (L(10, "pt"), 50, "Footnote menggunakan huruf Times New Roman ukuran font 10",
                             "ISU FH-I5: catatan tabel tidak diatur; usulan 10 pt seperti catatan kaki"),
    "numbering.float_scope": ("per_chapter", 73, P73_TABEL, "ISU FH-I5: penomoran tabel/gambar tidak diatur; usulan per bab"),
    "equation.alignment": ("center", 49, P49_ISI, "ISU FH-I5: persamaan tidak diatur pedoman FH; usulan di tengah"),
    "equation.indent": (L(0, "cm"), 49, P49_ISI, "ISU FH-I5: tidak diatur; usulan tanpa indentasi"),
    "equation.numbering_required": (True, 49, P49_ISI, "ISU FH-I5: tidak diatur; usulan diberi nomor per bab"),
    "lists.toc_title": ("DAFTAR ISI", 38, "ABSTRAK KATA PENGANTAR DAFTAR ISI", None),
    "lists.lof_title": ("DAFTAR GAMBAR", 39, "DAFTAR TABEL/GRAFIK (jika ada)",
                        "Pedoman menyebut DAFTAR TABEL/GRAFIK; gambar, grafik, dan diagram didaftar terpisah"),
    "lists.lot_title": ("DAFTAR TABEL", 39, "DAFTAR TABEL/GRAFIK (jika ada)", None),
    "lists.lol_title": ("DAFTAR LAMPIRAN", 52, "sampai dengan halaman Daftar Lampiran", None),
    "lists.toc_chapter_page_numbers": (True, 5, "Bentuk Penulisan Tugas Akhir", "Contoh Daftar Isi buku panduan: setiap baris bernomor halaman"),
    "citation.style": ("footnote", 56, "Penulisan Tugas Akhir menggunakan model footnote",
                       "Catatan kaki Turabian: rujukan lengkap pertama kali, berikutnya Ibid./Op. cit./Loc. cit."),
    "citation.language": ("indonesian", 57, "hanya nama penulis pertama saja disebutkan",
                          "ISU FH-I2: pedoman memakai \"et al.\" untuk lebih dari tiga penulis"),
    "citation.parenthetical_conjunction": ("default", 58, "Mochtar Kusumaatmadja dan Arief Sidharta", None),
    "bibliography.title": ("DAFTAR PUSTAKA", 66, "judul DAFTAR PUSTAKA", None),
    "bibliography.hanging_indent": (KETUKAN_5, 67, "baris ke-dua dan seterusnya dimulai penulisannya menjorok/masuk ke dalam",
                                    "Sama dengan indentasi alinea (1,27 cm); pedoman juga menyebut \"ketukan 8\""),
    "abstract.max_words": (300, 73, "tidak boleh lebih dari jumlah 250-300 kata-kata", "Minimal 250 kata belum dapat diperiksa sistem"),
    "cover.title_font_size": (L(16, "pt"), 49, "halaman judul diketik dengan Time New Roman ukuran font 16 dan tebal (bold)", None),
    "cover.doctype_font_size": (L(14, "pt"), 86, "SKRIPSI/MEMORANDUM HUKUM/STUDI KASUS (Time New Roman 14, semua huruf kapital)", None),
    "cover.purpose_font_size": (L(12, "pt"), 86, "memperoleh gelar Sarjana Hukum (Time New Roman 12)", None),
    "cover.name_font_size": (L(12, "pt"), 49, "Nama Mahasiswa dan NIM pada cover, diketik dengan Time New Roman ukuran font 12", None),
    "cover.footer_font_size": (L(14, "pt"), 49, "Nama Fakultas dan Universitas diketik dengan Time New Roman ukuran font 14",
                               "ISU FH-I6: Lampiran 7 menulis 16 pt; dipakai teks aturan (14 pt)"),
    "cover.title_top_space": (1, 86, "Lampiran 7. Cover", "ISU FH-I5: jarak tidak disebut; contoh: judul di baris teratas"),
    "cover.block_gap": (2, 86, "Lampiran 7. Cover", "ISU FH-I5: jarak antarblok sampul tidak disebut; usulan dari contoh"),
    "approval.heading_font_size": (L(12, "pt"), 87, "HALAMAN PENGESAHAN (Time New Roman 12, huruf kapital)", None),
    "approval.title_font_size": (L(16, "pt"), 87, "(JUDUL PENULISAN TUGAS AKHIR) (Time New Roman 16, huruf kapital)", None),
    "approval.by_font_size": (L(14, "pt"), 87, P87_DOCTYPE, "Baris jenis Tugas Akhir (SKRIPSI/MEMORANDUM HUKUM/STUDI KASUS)"),
    "approval.identity_indent": (L(3.5, "cm"), 87, "Program Studi : Ilmu Hukum",
                                 "Contoh: blok Nama/No. Mahasiswa/Program Studi menjorok ±3,5 cm dari margin kiri"),
}

ISSUES = [
    {"code": "FH-I1", "pages": [1, 3], "location": "sampul & Kata Pengantar (PDF 1 & 3)",
     "description": "Pedoman berlaku untuk Tahun Akademik 2018-2023 (Keputusan Dekan Fakultas Hukum, Juli 2018); "
                    "nomor keputusan tidak tercantum. Belum dipastikan apakah pedoman ini masih berlaku atau sudah ada revisi",
     "proposed_resolution": "Pakai sementara sampai fakultas mengonfirmasi; bila ada pedoman baru, buat pedoman baru dan "
                            "tandai pedoman ini superseded"},
    {"code": "FH-I2", "pages": [55, 56, 57, 63, 66, 68], "location": "hlm. 49-62 (PDF 55-68)",
     "description": "Rujukan wajib berupa catatan kaki (Turabian; Ibid., Op.cit., Loc.cit.; et al. untuk lebih dari tiga "
                    "penulis), bukan sitasi dalam kurung. Layout pack basic 0.3.0 mencetak sitasi sebagai catatan kaki "
                    "(biblatex verbose-trad2) dan daftar pustaka berjarak 2 spasi antarsumber; urutan unsur dan tanda "
                    "baca entri mengikuti gaya bawaan biblatex, belum dicocokkan butir per butir dengan contoh hlm. 50-62",
     "proposed_resolution": "Pakai catatan kaki otomatis; cocokkan hasil cetak dengan contoh rujukan pedoman dan skripsi FH "
                            "yang diterima, lalu sesuaikan string/urutan bila perlu"},
    {"code": "FH-I3", "pages": [51, 52], "location": "hlm. 45-46 (PDF 51-52)",
     "description": "Penomoran bab dan sub bab memakai BAB I. / A. / 1. / a. / 1). / a). / (a) / i. / i). Layout pack "
                    "0.3.0 menomori sub bab A. / 1. / a.; tingkat berikutnya ditulis sebagai daftar bernomor; \"BAB I\" "
                    "masih tercetak tanpa titik",
     "proposed_resolution": "Terima \"BAB I\" tanpa titik (sama dengan contoh Daftar Isi pedoman) atau tambahkan akhiran "
                            "titik di versi layout pack berikutnya"},
    {"code": "FH-I4", "pages": [53, 54], "location": "hlm. 47-48 (PDF 53-54)",
     "description": "Nomor halaman di kanan atas berjarak tiga spasi dari teks, tetapi halaman bertajuk (awal bab, DAFTAR "
                    "PUSTAKA sampai RIWAYAT HIDUP) di tengah bawah. Layout pack 0.3.0 membentuk keduanya; halaman "
                    "bertajuk bagian awal (Kata Pengantar, Daftar Isi) mengikuti posisi bagian awal (kanan atas)",
     "proposed_resolution": "Pakai: kanan atas untuk halaman biasa, tengah bawah untuk halaman bertajuk bagian inti dan akhir"},
    {"code": "FH-I5", "pages": [49, 50, 51, 73], "location": "hlm. 43-45 & 67 (PDF 49-51 & 73)",
     "description": "Tidak diatur tegas: perataan paragraf, perataan dan ukuran judul bab, format keterangan tabel/gambar "
                    "(label, posisi, pemisah, tebal, penomoran), persamaan, spasi daftar isi, catatan tabel, judul lebih "
                    "dari satu baris, jarak antarblok sampul",
     "proposed_resolution": "Pakai usulan di catatan setiap aturan (rata kiri-kanan; judul bab 12 pt tebal di tengah; "
                            "\"Tabel 3.1.\" di atas tabel, \"Gambar 3.1.\" di bawah gambar, label tebal, nomor per bab), "
                            "lalu sesuaikan dengan contoh skripsi FH yang diterima"},
    {"code": "FH-I6", "pages": [38, 39, 41, 49, 52, 53, 71, 86], "location": "hlm. 32-35, 43, 46-47, 65 & Lampiran 7",
     "description": "Pertentangan di dalam pedoman: (a) ukuran nama fakultas di sampul 14 pt (hlm. 43) vs 16 pt "
                    "(Lampiran 7); (b) urutan Abstrak/Kata Pengantar dan letak Riwayat Hidup berbeda antara Format "
                    "Skripsi (hlm. 32-35) dan daftar bagian pembuka (hlm. 65); (c) halaman judul dan persetujuan dihitung "
                    "i dan ii tanpa nomor dan abstrak iii, padahal Format Skripsi menyisipkan halaman pernyataan dan "
                    "pengesahan; (d) hlm. 47-48 menyebut BAB V dan \"disertasi\" padahal skripsi terdiri dari 4 bab",
     "proposed_resolution": "Ukuran ikut teks aturan (14 pt); urutan ikut Format Skripsi (Abstrak, Kata Pengantar; "
                            "Daftar Pustaka, Riwayat Hidup, Lampiran); halaman judul, pernyataan, dan pengesahan dihitung "
                            "tanpa nomor tercetak; penomoran halaman berlaku sampai bab terakhir (BAB IV)"},
    {"code": "FH-I7", "pages": [38, 72, 73, 86, 87, 88], "location": "hlm. 32, 66-67 & Lampiran 7-9",
     "description": "Belum dapat dibentuk atau diperiksa sistem: bagian pertama abstrak (nama, tahun, judul, jumlah "
                    "halaman, pembimbing di kiri atas) dan isi 5 alinea; logo sampul di antara tujuan dan \"Oleh:\" "
                    "(layout pack menaruh logo setelah nama); huruf 10 pt pada keterangan sidang; nama Ketua Bagian, "
                    "Penguji II dan III (belum ada di data dokumen); meterai Rp6.000 (kini Rp10.000, UU No. 10 Tahun "
                    "2020); minimal 50 halaman tanpa lampiran dan minimal 250 kata abstrak",
     "proposed_resolution": "Ketua Bagian diisi dari Koordinator Program Studi; nama Penguji II/III dan meterai dilengkapi "
                            "saat cetak; lainnya ditampilkan sebagai panduan bagi mahasiswa"},
    {"code": "FH-I8", "pages": [28, 30, 31, 32], "location": "hlm. 22-26 (PDF 28-32)",
     "description": "Usulan Penelitian (UP) disusun dengan butir A-H, bukan bab; ada empat model (Skripsi normatif, "
                    "Skripsi empiris, Memorandum Hukum, Studi Kasus). Template UP memetakan butir B-F Model I ke BAB I-V; "
                    "identitas mahasiswa (butir A) ada di halaman judul",
     "proposed_resolution": "Template UP Skripsi Model I dulu; model lain dibuat setelah format UP dikonfirmasi fakultas"},
]

DOCTYPE = {"skripsi": "SKRIPSI", "memorandum_hukum": "MEMORANDUM HUKUM", "studi_kasus": "STUDI KASUS"}
FORM = {"skripsi": "Skripsi", "memorandum_hukum": "Memorandum Hukum", "studi_kasus": "Studi Kasus"}
INSTITUTION = ["FAKULTAS HUKUM", "UNIVERSITAS SYIAH KUALA", "DARUSSALAM – BANDA ACEH", "{year}"]
IDENTITY = ["Nama Mahasiswa|{author}", "No. Mahasiswa|{student_id}", "Program Studi|{study_program}"]
NBSP = "\u00a0"  # baris kosong untuk ruang tanda tangan pada teks kaki halaman


def title_page(doc_type: str, purpose: str, page: int, quote: str) -> dict:
    return {"key": "title_page", "kind": "generated", "source": "title_page", "required": True,
            "toc_title": None, "hide_page_number": True,
            "requires_metadata": ["title", "author", "student_id", "degree", "year"],
            "params": {"doc_type": doc_type, "purpose": purpose, "by_label": "Oleh:", "logo_asset": "logo",
                       "logo_width": "4cm", "institution_lines": INSTITUTION},
            "source_ref": {"page": page, "quote": quote}}


def statement(form: str) -> dict:
    return {"key": "originality_statement", "kind": "generated", "source": "statement", "required": True,
            "title": "PERNYATAAN KEASLIAN", "toc_title": "HALAMAN PERNYATAAN KEASLIAN PENULISAN", "hide_page_number": True,
            "requires_metadata": ["author", "student_id", "title"],
            "params": {
                "intro": "Yang bertanda tangan di bawah ini:",
                "identity": ["Nama|{author}", "NIM|{student_id}", f"Jenis Tugas Akhir dalam bentuk|{form}",
                             "Judul Penulisan Tugas Akhir|{title}"],
                "paragraphs": [
                    (f"menyatakan bahwa Tugas Akhir (TA) dalam bentuk {form} merupakan hasil karya saya sendiri dan "
                     "bukan merupakan plagiat atau duplikasi hak cipta orang lain. Apabila dikemudian hari terbukti "
                     "bahwa TA ini merupakan plagiat atau duplikasi pelanggaran terhadap hak cipta orang lain, maka "
                     "saya bersedia menerima sanksi akademik sesuai ketentuan yang berlaku di Fakultas Hukum "
                     "Universitas Syiah Kuala."),
                    ("Demikian pernyataan ini dibuat dalam keadaan sadar, sehat walafiat, dan tanpa tekanan dari "
                     "pihak manapun juga.")],
                "place_date": "Banda Aceh, {signed_date}", "closing_label": "Yang menyatakan,",
                "signer_name": "{author}", "signer_id": "NIM {student_id}", "identity_line_spacing": "body"},
            "source_ref": {"page": 88, "quote": "Format Lembar Pernyataan Keaslian"}}


def approval(doc_type: str) -> dict:
    return {"key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
            "toc_title": "HALAMAN PENGESAHAN", "hide_page_number": True,
            "requires_metadata": ["title", "author", "student_id", "study_program", "supervisors.0.name", "dean.name",
                                  "program_coordinator.name"],
            "params": {"heading": "HALAMAN PENGESAHAN", "by_label": doc_type, "identity": IDENTITY,
                       "approve_label": "Telah dipertahankan dihadapan sidang penguji,\npada tanggal {passed_date}\n"
                                        "dan dinyatakan telah memenuhi syarat untuk diterima\nDEWAN PENGUJI",
                       "signatures_1": ["Ketua,|{program_coordinator.name}|NIP. {program_coordinator.nip}",
                                        "Pembimbing/Penguji I,|{supervisors.0.name}|NIP. {supervisors.0.nip}"],
                       "acknowledge_label": "",
                       "signatures_2": ["Penguji II,||NIP.", "Penguji III,||NIP."],
                       "footer": ["Banda Aceh, {approved_date}", "Dekan Fakultas Hukum", "Universitas Syiah Kuala,",
                                  NBSP, NBSP, "{dean.name}", "NIP. {dean.nip}"],
                       "line_spacing": "1"},
            "source_ref": {"page": 87, "quote": "Halaman Pengesahan Tugas Akhir"}}


def chapter(n: int, title: str, page: int, quote: str, headings: list[str] | None = None) -> dict:
    item = {"key": f"chapter_{n}", "kind": "editable", "render_as": "chapter", "title": title, "title_locked": True,
            "required": True, "min": 1, "max": 1}
    if headings:
        item["default_headings"] = headings
    item["source_ref"] = {"page": page, "quote": quote}
    return item


FRONT_TEXT = [
    {"key": "abstract_id", "kind": "editable", "render_as": "abstract", "title": "ABSTRAK", "title_locked": True,
     "toc_title": "ABSTRAK", "required": True, "min": 1, "max": 1,
     "source_ref": {"page": 72, "quote": "Abstrak adalah rangkaian isi penulisan"}},
    {"key": "foreword", "kind": "editable", "render_as": "unnumbered_chapter", "title": "KATA PENGANTAR",
     "title_locked": True, "toc_title": "KATA PENGANTAR", "required": True, "min": 1, "max": 1,
     "source_ref": {"page": 71, "quote": "Kata pengantar berisi ucapan puji syukur"}},
]
LISTS = [
    {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "DAFTAR ISI",
     "source_ref": {"page": 38, "quote": "ABSTRAK KATA PENGANTAR DAFTAR ISI"}},
    {"key": "lot", "kind": "generated", "source": "list_of_tables", "toc_title": "DAFTAR TABEL", "min_items": 1,
     "source_ref": {"page": 39, "quote": "DAFTAR TABEL/GRAFIK (jika ada)"}},
    {"key": "lof", "kind": "generated", "source": "list_of_figures", "toc_title": "DAFTAR GAMBAR", "min_items": 1,
     "source_ref": {"page": 39, "quote": "DAFTAR TABEL/GRAFIK (jika ada)"}},
    {"key": "loa", "kind": "generated", "source": "list_of_appendices", "toc_title": "DAFTAR LAMPIRAN", "min_items": 1,
     "source_ref": {"page": 52, "quote": "sampai dengan halaman Daftar Lampiran"}},
]
BIBLIOGRAPHY = {"key": "bibliography", "kind": "generated", "source": "bibliography", "required": True,
                "toc_title": "DAFTAR PUSTAKA", "source_ref": {"page": 41, "quote": "DAFTAR PUSTAKA RIWAYAT HIDUP LAMPIRAN"}}
BIODATA = {"key": "biodata", "kind": "editable", "render_as": "unnumbered_chapter", "title": "RIWAYAT HIDUP",
           "title_locked": True, "toc_title": "RIWAYAT HIDUP", "required": False, "min": 0, "max": 1,
           "source_ref": {"page": 73, "quote": "hidup singkat Tugas Akhir bersifat pilihan (optional)"}}


def appendix(page: int = 73, quote: str = "setiap lampiran diberi nomor urut dengan angka Arab") -> dict:
    return {"key": "appendix", "kind": "editable", "render_as": "appendix", "toc_title": "LAMPIRAN", "repeatable": True,
            "min": 0, "max": None, "source_ref": {"page": page, "quote": quote}}


PURPOSE_TA = "Diajukan untuk melengkapi syarat\nmemperoleh gelar {degree}"
PENUTUP = ["Kesimpulan", "Saran"]


def thesis(variant: str, chapters: list[dict]) -> list[dict]:
    """Tugas Akhir (Skripsi/Memorandum Hukum/Studi Kasus): urutan mengikuti Format Skripsi (PDF 38-41). Ketentuan
    pembukaan dan penutup skripsi berlaku juga untuk studi kasus dan memorandum hukum (PDF 43)."""
    return [title_page(DOCTYPE[variant], PURPOSE_TA, 86, "Lampiran 7. Cover"), statement(FORM[variant]),
            approval(DOCTYPE[variant]), *FRONT_TEXT, *LISTS, *chapters, BIBLIOGRAPHY, BIODATA, appendix()]


SKRIPSI = thesis("skripsi", [
    chapter(1, "PENDAHULUAN", 39, "BAB I. PENDAHULUAN A. Latar Belakang",
            ["Latar Belakang", "Identifikasi Masalah", "Ruang Lingkup dan Tujuan Penulisan", "Kegunaan Penelitian",
             "Keaslian Penelitian", "Kerangka Pemikiran/Tinjauan Kepustakaan", "Metode Penelitian",
             "Sistematika Pembahasan"]),
    chapter(2, "KERANGKA PEMIKIRAN", 39, "BAB II. KERANGKA PEMIKIRAN (diberikan judul sesuai topik penelitian)"),
    chapter(3, "HASIL PENELITIAN DAN PEMBAHASAN", 40, "BAB III. HASIL PENELITIAN DAN PEMBAHASAN"),
    chapter(4, "PENUTUP", 40, "BAB IV. PENUTUP A. Kesimpulan", PENUTUP),
])

MEMORANDUM = thesis("memorandum_hukum", [
    chapter(1, "PENDAHULUAN", 42, "Kasus posisi dan permasalahan hukum, ruang lingkup, tujuan penulisan",
            ["Kasus Posisi", "Permasalahan Hukum", "Ruang Lingkup", "Tujuan Penulisan", "Metode Penelitian",
             "Sistematika Pembahasan"]),
    chapter(2, "PEMERIKSAAN DOKUMEN", 42, "b) Pemeriksaan dokumen"),
    chapter(3, "PENDAPAT HUKUM", 42, "c) Pendapat hukum (memberikan alternatif"),
    chapter(4, "PENUTUP", 42, "d) Penutup", PENUTUP),
])

STUDI_KASUS = thesis("studi_kasus", [
    chapter(1, "PENDAHULUAN", 46, "I. Pendahuluan, Latar Belakang Pemilihan Kasus",
            ["Latar Belakang Pemilihan Kasus", "Kasus Posisi", "Masalah Hukum", "Ruang Lingkup", "Tujuan Penulisan",
             "Metode Penelitian", "Sistematika Pembahasan"]),
    chapter(2, "RINGKASAN PUTUSAN", 46, "II. Ringkasan Putusan"),
    chapter(3, "PERTIMBANGAN HUKUM DAN ANALISIS PUTUSAN", 46, "III. Pertimbangan Hukum dan Analisis Putusan"),
    chapter(4, "PENUTUP", 46, "IV. Penutup", PENUTUP),
])

# Usulan Penelitian (UP) Skripsi Model I, Yuridis Normatif (PDF 28-29). Lembar pengesahan: Lampiran 3 (PDF 82).
UP_APPROVAL = {
    "key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
    "toc_title": "LEMBAR PENGESAHAN", "hide_page_number": True,
    "requires_metadata": ["title", "author", "student_id", "study_program", "supervisors.0.name",
                          "program_coordinator.name"],
    "params": {"heading": "HALAMAN PENGESAHAN", "by_label": "SKRIPSI", "identity": IDENTITY,
               "approve_label": "Telah diseminarkan dihadapan Dewan Pengarah,\npada tanggal {passed_date}\n"
                                "dan dinyatakan telah memenuhi syarat untuk diterima\nDEWAN PENGARAH",
               "signatures_1": ["Ketua Bagian/Program/Sekretaris,|{program_coordinator.name}|NIP. {program_coordinator.nip}",
                                "Pengarah I,|{supervisors.0.name}|NIP. {supervisors.0.nip}"],
               "acknowledge_label": "",
               "signatures_2": ["Pengarah II,||NIP.", "Pengarah III,||NIP."],
               "footer": ["Banda Aceh, {approved_date}", "Ketua Bagian/Program", NBSP, NBSP,
                          "{program_coordinator.name}", "NIP. {program_coordinator.nip}"],
               "line_spacing": "1"},
    "source_ref": {"page": 82, "quote": "Halaman Pengesahan telah Seminar UP"}}

USULAN = [
    title_page("USULAN PENELITIAN\nSKRIPSI", "Diajukan untuk Seminar Usulan Penelitian (SUP)", 28, "LEMBAR SAMPUL UP"),
    UP_APPROVAL,
    {**LISTS[0], "source_ref": {"page": 28, "quote": "LEMBAR SAMPUL UP LEMBAR PENGESAHAN"}},
    *LISTS[1:],
    chapter(1, "PENDAHULUAN", 28, "B. Pendahuluan 1. Latar Belakang",
            ["Latar Belakang", "Identifikasi Masalah", "Ruang Lingkup dan Tujuan Penelitian", "Kegunaan Penelitian",
             "Keaslian Penelitian"]),
    chapter(2, "KERANGKA PEMIKIRAN", 28, "C. Kerangka Pemikiran"),
    chapter(3, "METODE PENELITIAN", 28, "D. Metode Penelitian",
            ["Jenis/Sifat Penelitian dan Pendekatan Penelitian", "Tahap Penelitian dan Bahan Penelitian",
             "Alat dan Teknik Pengumpulan Data", "Analisis Data"]),
    chapter(4, "JADWAL PENELITIAN", 29, "E. Jadwal Penelitian"),
    chapter(5, "KERANGKA PENULISAN", 29, "F. Kerangka Penulisan"),
    {**BIBLIOGRAPHY, "source_ref": {"page": 29, "quote": "G. Daftar Pustaka"}},
    appendix(29, "H. Lampiran-Lampiran"),
]


# Aturan layout pack 0.3.0: diberi kode SETELAH aturan lama agar kode aturan yang sudah disetujui tidak bergeser.
LAYOUT_030 = ["heading.section.number_format", "heading.subsection.font_size", "page.chapter_margin_top",
              "pagination.chapter_page_position", "caption.font_size", "spacing.bibliography_entry_gap"]


def _ordered(table: dict) -> list:
    return sorted(k for k in table if k not in LAYOUT_030) + [k for k in LAYOUT_030 if k in table]


def rules() -> dict:
    out = {}
    for i, key in enumerate(_ordered(RULES), start=1):
        value, page, quote, note = RULES[key]
        out[key] = {"value": value, "status": "extracted",
                    "source": {"guideline_rule_id": f"{GUIDELINE}-R{i:03d}", "page": page, "quote": quote,
                               "inherited_from": None, "note": note}}
    return out


def template(code: str, name: str, document_type: str, variant: str | None, structure: list[dict],
             study_program: str | None = PRODI) -> dict:
    return {
        "schema_version": "1.0.0",
        "template": {
            "code": code, "name": name, "university": "Universitas Syiah Kuala", "faculty": FACULTY,
            "study_program": study_program, "document_type": document_type, "variant": variant, "version": "0.1.0",
            "status": "draft", "is_dummy": False, "layout_pack": {"name": "basic", "version": "0.3.0"},
            "guideline": {"id": GUIDELINE, "title": FULL, "issued": "2018-07-01", "scope": "faculty"},
        },
        "rules": rules(),
        "structure": structure,
    }


# Template prodi Ilmu Hukum (pedoman ini panduan Prodi Hukum) + template umum FH untuk prodi lain, yang juga dapat
# dijadikan induk template prodi turunan untuk menambahkan ketentuan khusus prodi.
OUTPUTS = {
    "skripsi-ilmu-hukum.json": template(
        "FH-USK-2018-SKRIPSI-HK", f"Template Tugas Akhir - {PRODI} - {FULL}", "undergraduate_thesis", "skripsi", SKRIPSI),
    "memorandum-hukum-ilmu-hukum.json": template(
        "FH-USK-2018-MEMORANDUM-HK", f"Template Tugas Akhir (Memorandum Hukum) - {PRODI} - {FULL}",
        "undergraduate_thesis", "memorandum_hukum", MEMORANDUM),
    "studi-kasus-ilmu-hukum.json": template(
        "FH-USK-2018-STUDIKASUS-HK", f"Template Tugas Akhir (Studi Kasus) - {PRODI} - {FULL}", "undergraduate_thesis",
        "studi_kasus", STUDI_KASUS),
    "usulan-penelitian-skripsi-ilmu-hukum.json": template(
        "FH-USK-2018-UP-HK", f"Template Tugas Akhir - {PRODI} - {FULL}", "undergraduate_thesis_proposal",
        "yuridis_normatif", USULAN),
    "tugas-akhir.json": template(
        "FH-USK-2018-TA", f"Template Tugas Akhir - {FULL}", "undergraduate_thesis", "skripsi", SKRIPSI, None),
    "proposal-tugas-akhir.json": template(
        "FH-USK-2018-PROPOSAL", f"Template Tugas Akhir - {FULL}", "undergraduate_thesis_proposal",
        "yuridis_normatif", USULAN, None),
}

SEED = ROOT / "apps" / "api" / "seed" / "fh-usk-2018" / "guideline.json"
GUIDELINE_SEED = {
    "_note": "Dibangun oleh poc/scripts/build_fh_template.py. Aturan diambil dari template di template-library agar provenance tunggal.",
    "university_code": "USK",
    "faculty_code": "FH",
    "guideline": {
        "code": GUIDELINE, "title": FULL, "issuer": "Dekan Fakultas Hukum Universitas Syiah Kuala",
        "document_number": None, "issued_on": "2018-07-01", "effective_from": "2018-07-01",
        "page_count": 93, "printed_page_offset": 6, "status": "active",
        "notes": "Panduan Tugas Akhir Program Studi Hukum Fakultas Hukum USK Tahun Akademik 2018-2023, ditetapkan "
                 "Keputusan Dekan (Juli 2018; tanggal & nomor tidak tercantum). Halaman PDF = halaman tercetak + 6.",
    },
    "template_files": [f"template-library/{LIB.name}/{name}" for name in OUTPUTS],
    "extraction_method": "ai_assisted",
    "issues_decision": "Usulan sementara, belum diputuskan pemilik pedoman FH.",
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
    add_magister(LIB / "tugas-akhir.json", SEED, issue_code="FH-I9", official=False, pages=None)
