"""Bangun template draf Tugas Akhir Fakultas Teknik USK: SATU template umum (D3/S1) dengan pilihan format dokumen.

Fakultas Teknik belum punya panduan tugas akhir tingkat fakultas; prodi menerbitkan panduannya sendiri. Panduan prodi
berbeda (gaya rujukan, margin, nomor halaman, judul bab, halaman awal), tetapi tidak dibuat template terpisah: template
umum memuat pilihan format yang dipilih mahasiswa di data dokumen (template.schema.json `options`):
- "Format prodi": Umum/Teknik Komputer (bawaan), Teknik Industri, Teknik Mesin, D3 Teknik Listrik. Setiap format
  membawa aturan yang berbeda (bersumber dari pedoman prodinya) dan susunan bagiannya; key bagian sama, jadi isi
  dokumen tetap dipakai bila format diganti.
- "Gaya rujukan": ikuti format prodi, APA, IEEE, atau Harvard.

  FT-USK       Template umum: pedoman Teknik Komputer v1.0 -> Tugas Akhir + Proposal (cakupan Fakultas Teknik)
  FT-USK-TI    Panduan Tugas Akhir Prodi Teknik Industri v2.0 (April 2020; 70 hlm.)        -> pilihan format
  FT-USK-TK    Buku Pedoman Penulisan Tugas Akhir Prodi Teknik Komputer v1.0 (2018; 56 hlm.) -> format umum
  FT-USK-TM    Buku Panduan Penulisan Proposal TA dan TA Prodi Teknik Mesin (September 2020; 51 hlm.) -> pilihan format
  FT-USK-D3TL  Panduan Penulisan Laporan TA Diploma III Teknik Listrik v2 (Februari 2022; 32 hlm.) -> pilihan format

Nomor halaman = halaman FISIK PDF, sehingga penampil PDF di menu Pedoman langsung membuka halaman yang benar.
Kutipan disalin dari lapisan teks PDF (termasuk salah ketik aslinya) agar lulus pemeriksaan kutipan otomatis.
Contoh halaman (sampul, pengesahan, halaman bab) pada pedoman Teknik Komputer, Teknik Mesin, dan D3 berupa gambar
tanpa teks; nilai dari gambar itu dikutip dengan teks di sekitarnya dan diberi catatan "dari Gambar x.y".

Status semua aturan: `extracted` (belum diverifikasi approver, ADR-004): template TIDAK dapat diterbitkan sampai
setiap aturan disetujui. Nilai yang tidak diatur tegas, bertentangan, atau belum dapat dibentuk layout pack diberi
catatan "ISU <kode>" dan dicatat sebagai isu pedoman (apps/api/seed/ft-usk-*/guideline.json).

Jalankan:  python poc/scripts/build_ft_template.py
Output:    template-library/fakultas-teknik/*.json, apps/api/seed/ft-usk{,-ti,-tk,-tm,-d3tl}/guideline.json
"""

import json
from pathlib import Path

from magister import add_magister

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "template-library" / "fakultas-teknik"
FACULTY = "Fakultas Teknik"
UNIV = "Universitas Syiah Kuala"
NBSP = "\u00a0"  # baris kosong untuk ruang tanda tangan pada teks kaki halaman
DOTS = "...................................."  # nama penanda tangan yang belum ada di data dokumen


def L(a, u):
    return {"amount": a, "unit": u}


# Konversi "spacing after N pt" (Word) ke kelipatan spasi tunggal: satu spasi tunggal Times 12 pt ≈ 13,8 pt.
# Jarak judul = spasi baris isi (1,5) + ruang tambahan; mis. 1,5 + 48/13,8 ≈ 5 spasi.
KETUKAN_7 = L(1.78, "cm")  # 7 ketukan mesin ketik pica (10 ketukan per inci) = 0,7 inci


# =================================================================================================================
# Teknik Industri (FT-USK-TI)
# =================================================================================================================

TI_P22 = "ditulis pada kertas ukuran A4 80-gram dengan huruf Times New Roman, spasi 1,5"
TI_P22_MARGIN = "margin kiri 4 cm (3 cm untuk halaman depan) serta kanan/atas/bawah 3 cm"
TI_P22_HAL = "Penomoran halaman diletakkan pada bagian tengah di bawah"
TI_P42_BAB = "16 pt, Times New Roman, Bold, Uppercase, Heading 1"
TI_P42_JUDUL = "16 pt, Times New Roman, Bold, Capitalize Each Word, Heading 1"
TI_P42_SUB = "14 pt, Times New Roman, Bold, Capitalize Each Word, Heading 2"
TI_P42_ISI = "12 pt, Times New Roman, Regular spacing 1.5"
TI_P40_CAP = "Judul gambar diletakkan di bawah gambar dan tengah halaman"
TI_P43_CAP = "10 pt, regular, bold, Sentences case, spacing 1.5, after 6 pt"
TI_P40_EQ = "Formula matematika atau rumus ditulis menggunakan menu"

TI_RULES = {
    "document.language": ("indonesian", 32, "bahasa Indonesia dan Inggris",
                          "Naskah berbahasa Indonesia; abstrak juga dalam bahasa Inggris"),
    "page.paper_size": ("A4", 22, TI_P22, None),
    "page.orientation": ("portrait", 22, TI_P22, "A4 potret (contoh halaman Gambar 3.1)"),
    "page.margin_top": (L(3, "cm"), 22, TI_P22_MARGIN, None),
    "page.margin_bottom": (L(3, "cm"), 22, TI_P22_MARGIN, None),
    "page.margin_left": (L(4, "cm"), 22, TI_P22_MARGIN,
                         "ISU TI-I2: halaman depan (sampul) bermargin kiri 3 cm; layout pack memakai 4 cm untuk semua halaman"),
    "page.margin_right": (L(3, "cm"), 22, TI_P22_MARGIN, None),
    "typography.font_family": ("TeX Gyre Termes", 22, TI_P22,
                               "Times New Roman diganti klon metrik bebas lisensi TeX Gyre Termes (ukuran huruf identik)"),
    "typography.font_size": (L(12, "pt"), 23, "Times New Roman,12 pt, regular", None),
    "typography.line_spacing": (1.5, 22, TI_P22, None),
    "paragraph.alignment": ("justify", 42, TI_P42_ISI, "Contoh Gambar 3.17: paragraf rata kiri-kanan"),
    "paragraph.first_line_indent": (L(1, "cm"), 42, "Indent, 1 cm", None),
    "paragraph.indent_after_heading": (False, 42, "Rapat kiri margin (khusus untuk awal paragraph setiap BAB atau SubBBAB",
                                       None),
    "paragraph.space_after": (L(0, "pt"), 42, TI_P42_ISI, "Contoh Gambar 3.17: tanpa ruang antarparagraf"),
    "heading.chapter.label_prefix": ("BAB", 42, TI_P42_BAB, "Baris penunjuk bab: \"BAB 2\""),
    "heading.chapter.number_style": ("arabic", 30, "Bab 1 Pendahuluan 1.1 Latar Belakang", None),
    "heading.chapter.alignment": ("center", 42, TI_P42_BAB, "Contoh Gambar 3.17: judul bab di tengah"),
    "heading.chapter.font_size": (L(16, "pt"), 42, TI_P42_BAB, None),
    "heading.chapter.uppercase": (False, 42, TI_P42_JUDUL,
                                  "Penunjuk \"BAB 2\" kapital, judul \"Landasan Teori\" Huruf Awal Kapital"),
    "heading.section.font_size": (L(14, "pt"), 42, TI_P42_SUB, "Subbab tingkat 1 (Heading 2)"),
    "heading.subsection.font_size": (L(12, "pt"), 42, "12 pt, Times New Roman, Bold, Capitalize Each Word, Heading 3",
                                     "Subbab tingkat 2 (Heading 3)"),
    "heading.section.uppercase": (False, 42, TI_P42_SUB, None),
    "heading.numbering_depth": (2, 36, "Daftar isi sebaiknya ditulis maksimal tiga (3) level saja",
                                "Tiga tingkat: bab, subbab (2.1), subbab tingkat 2 (2.1.1)"),
    "heading.max_level": (2, 38, "heading 3 Subbab-2 (level 3)", None),
    "heading.appendix.label_prefix": ("Lampiran", 28, "Lampirkan dokumen-dokumen penting yang berhubungan dengan penelitian",
                                      "ISU TI-I5: format judul lampiran tidak diatur; usulan \"Lampiran 1\""),
    "heading.appendix.number_style": ("arabic", 28, "Lampirkan dokumen-dokumen penting yang berhubungan dengan penelitian",
                                      "ISU TI-I5: usulan angka Arab"),
    "heading.appendix.alignment": ("center", 28, "Lampirkan dokumen-dokumen penting yang berhubungan dengan penelitian",
                                   "ISU TI-I5: usulan di tengah seperti judul bab"),
    "spacing.chapter_number_to_title": (1, 42, TI_P42_JUDUL, "\"BAB 2\" dan judulnya berurutan tanpa baris kosong"),
    "spacing.chapter_title_after": (5, 42, "Spacing after 48 pt", "1,5 spasi + 48 pt (≈ 3,5 spasi tunggal)"),
    "spacing.section_before": (3.25, 42, "Spacing after 24 pt", "1,5 spasi + 24 pt (≈ 1,75 spasi tunggal)"),
    "spacing.section_after": (1.5, 42, TI_P42_SUB, "Contoh: paragraf langsung di bawah judul subbab"),
    "spacing.subsection_before": (3.25, 42, "Spacing after 24 pt", None),
    "spacing.subsection_after": (1.5, 42, "12 pt, Times New Roman, Bold, Capitalize Each Word, Heading 3", None),
    "spacing.heading_multiline": (1, 34, "14 pt, bold, Uppercase, spacing 1",
                                  "ISU TI-I5: judul lebih dari satu baris tidak diatur; usulan 1 spasi seperti contoh"),
    "spacing.float_before": (1.5, 43, TI_P43_CAP, "ISU TI-I5: jarak teks–gambar tidak diatur; usulan tanpa ruang tambahan"),
    "spacing.float_after": (1.5, 43, TI_P43_CAP, "ISU TI-I5: usulan tanpa ruang tambahan"),
    "spacing.caption_multiline": (1.5, 43, TI_P43_CAP, None),
    "spacing.table_content": (1, 43, "12 pt, regular, Sentences case, spacing 1", None),
    "spacing.abstract": (1, 32, "Format penulisan ini mengikuti format umum, namun dengan spasi single", None),
    "spacing.toc": (1.5, 39, "Times New Roman, 12 pt, regular, spacing 1.5", None),
    "spacing.toc_chapter_gap": (0, 39, "Times New Roman, 12 pt, regular, spacing 1.5",
                                "Contoh Gambar 3.14: tanpa baris kosong antarbab"),
    "spacing.quote": (1, 44, "12 pt, regular spacing 1",
                      "ISU TI-I5: kutipan panjang tidak diatur; usulan 1 spasi seperti daftar pustaka"),
    "spacing.bibliography": (1, 44, "12 pt, regular spacing 1", None),
    "spacing.bibliography_entry_gap": (1.87, 44, "Spacing after 12 pt",
                                       "1 spasi + 12 pt setelah tiap sumber (12 pt ≈ 0,87 spasi tunggal Times 12 pt)"),
    "pagination.front_matter_style": ("roman_lower", 30, "nomor halaman angka romawi", None),
    "pagination.front_matter_position": ("bottom_center", 22, TI_P22_HAL, None),
    "pagination.main_matter_style": ("arabic", 30, "nomor halaman angka", None),
    "pagination.main_matter_position": ("bottom_center", 22, TI_P22_HAL, None),
    "pagination.footer_distance": (L(1.25, "cm"), 23, "1,25 cm 1,25 cm Batas margin",
                                   "Gambar 3.1: nomor halaman 1,25 cm dari tepi bawah kertas"),
    "caption.figure.label": ("Gambar", 43, "Nomor BAB.Nomor gambar", None),
    "caption.figure.position": ("below", 40, TI_P40_CAP, None),
    "caption.table.label": ("Tabel", 43, "Nomor BAB.Nomor gambar", None),
    "caption.table.position": ("above", 40, "judul tabel diletakkan di atas tabel dan tengah halaman", None),
    "caption.label_separator": ("space", 43, "Nomor BAB.Nomor gambar", "Contoh: \"Gambar 3.1 Sistem antrian\""),
    "caption.label_bold": (True, 43, TI_P43_CAP, "Label tebal, judul biasa"),
    "caption.font_size": (L(10, "pt"), 43, TI_P43_CAP, None),
    "caption.single_line_center": (True, 40, TI_P40_CAP, None),
    "caption.multiline_hang": (False, 40, TI_P40_CAP, "Keterangan di tengah halaman tanpa indentasi gantung"),
    "table.note_font_size": (L(10, "pt"), 43, "10 pt, regular, Sentences case, spacing 1.5, after 6 pt", "Baris \"Sumber:\""),
    "numbering.float_scope": ("per_chapter", 43, "Nomor BAB.Nomor gambar", None),
    "equation.alignment": ("center", 40, "dengan format italic dan diletakkan di tengah halaman", None),
    "equation.indent": (L(0, "cm"), 40, "dengan format italic dan diletakkan di tengah halaman", None),
    "equation.numbering_required": (True, 40, "Nomor rumus diletakkan pada posisi paling kanan setelah rumus", None),
    "lists.toc_title": ("Daftar Isi", 30, "Daftar Isi Daftar Gambar Daftar Tabel", None),
    "lists.lof_title": ("Daftar Gambar", 30, "Daftar Isi Daftar Gambar Daftar Tabel", None),
    "lists.lot_title": ("Daftar Tabel", 30, "Daftar Isi Daftar Gambar Daftar Tabel", None),
    "lists.lol_title": ("Daftar Lampiran", 28, "Lampirkan dokumen-dokumen penting yang berhubungan dengan penelitian",
                        "ISU TI-I5: daftar lampiran tidak disebut; hanya tercetak bila ada lampiran"),
    "lists.toc_chapter_page_numbers": (True, 39, "Pernyataan Keaslian Tugas Akhir", "Contoh Gambar 3.14"),
    "citation.style": ("apa", 42, "Daftar pustaka ditulis menggunakan format APA", None),
    "citation.language": ("english", 44, "(Saputra et al., 2018)",
                          "Contoh memakai \"et al.\" dan \"&\" bawaan Mendeley (APA)"),
    "citation.parenthetical_conjunction": ("&", 44, "Lukitosari, V., Suparno, Pujawan, I. N., & Widodo, B. (2019)", None),
    "bibliography.title": ("Daftar Pustaka", 30, "Bab 5 Kesimpulan dan Saran Daftar Pustaka", None),
    "bibliography.hanging_indent": (L(1.27, "cm"), 44, "Format Daftar Pustaka",
                                    "ISU TI-I5: tidak disebut; APA baku 0,5 inci (1,27 cm)"),
    "abstract.keywords_min": (5, 32, "Tuliskan juga minimal 5 (lima) kata kunci dari penelitian", None),
    "cover.title_font_size": (L(14, "pt"), 31, "14 pt, bold, Uppercase, spacing 1,5", None),
    "cover.doctype_font_size": (L(14, "pt"), 31, "14 pt, bold, Uppercase, spacing 1,5", "Baris \"SKRIPSI\""),
    "cover.purpose_font_size": (L(12, "pt"), 31, "12 pt, bold, Sentence case, space 1", None),
    "cover.name_font_size": (L(14, "pt"), 31, "14 pt, bold, Capitalize Each Word, spacing 1,5", None),
    "cover.footer_font_size": (L(14, "pt"), 31, "14 pt, bold, Uppercase, spacing 1,5", None),
    "cover.title_top_space": (1, 31, "14 pt, bold, Uppercase, spacing 1,5", "Judul di baris teratas"),
    "cover.block_gap": (3.5, 31, "Spacing after 48 pt", "48 pt ≈ 3,5 spasi tunggal"),
    "approval.heading_font_size": (L(16, "pt"), 34, "16 pt, bold, Capitalize Each Word, spacing 1", None),
    "approval.title_font_size": (L(14, "pt"), 34, "14 pt, bold, Uppercase, spacing 1", None),
    "approval.by_font_size": (L(14, "pt"), 34, "14 pt, bold, Uppercase, spacing 1,5", "Baris \"SKRIPSI\""),
    "approval.identity_indent": (L(0, "cm"), 33, "Tugas akhir yang diajukan oleh:",
                                 "Gambar 3.8: Nama/NPM/Judul rata margin kiri"),
}

TI_ISSUES = [
    {"code": "TI-I1", "pages": [3], "location": "Kata Pengantar (PDF 3)",
     "description": "Panduan Tugas Akhir Prodi Teknik Industri v2.0 bertanggal 27 April 2020 tanpa nomor keputusan; "
                    "belum dipastikan apakah sudah ada revisi",
     "proposed_resolution": "Pakai sementara sampai prodi mengonfirmasi; bila ada versi baru, buat pedoman baru"},
    {"code": "TI-I2", "pages": [22, 23], "location": "3.1 Format Umum (PDF 22-23)",
     "description": "Margin kiri 3 cm khusus halaman depan (sampul); layout pack memakai satu margin untuk semua halaman",
     "proposed_resolution": "Sementara 4 cm untuk semua halaman; margin khusus sampul ditambahkan di versi layout pack berikutnya"},
    {"code": "TI-I3", "pages": [42, 43], "location": "Gambar 3.17-3.19 (PDF 42-43)",
     "description": "Subbab tingkat 2 (Heading 3) 12 pt dan keterangan gambar/tabel 10 pt sudah dibentuk layout pack "
                    "0.3.0. Yang belum: jarak 6 pt setelah keterangan (mengikuti jarak sesudah gambar/tabel)",
     "proposed_resolution": "Terima jarak sesudah gambar/tabel yang ada; cocokkan dengan skripsi TI yang diterima"},
    {"code": "TI-I4", "pages": [44], "location": "Gambar 3.20 (PDF 44)",
     "description": "Daftar pustaka berjarak 12 pt antarsumber (spacing after 12 pt). Layout pack 0.3.0 membentuknya "
                    "lewat jarak antarsumber 1,87 spasi (1 spasi + 12 pt)",
     "proposed_resolution": "Pakai; periksa hasil cetak terhadap Gambar 3.20"},
    {"code": "TI-I5", "pages": [28, 34, 40, 43, 44], "location": "Bab 3 (PDF 28-44)",
     "description": "Tidak diatur tegas: format judul dan daftar lampiran, jarak teks dengan gambar/tabel, kutipan "
                    "panjang, judul lebih dari satu baris, indentasi gantung daftar pustaka",
     "proposed_resolution": "Pakai usulan di catatan setiap aturan, lalu sesuaikan dengan contoh skripsi TI yang diterima"},
    {"code": "TI-I6", "pages": [24, 25, 26, 31, 34], "location": "Gambar 3.2-3.4, 3.6 & 3.9 (PDF 24-34)",
     "description": "Belum dapat dibentuk sistem: proposal disusun per poin A-K (bukan bab); di sampul, logo di antara "
                    "\"(Program Studi Teknik Industri)\" dan nama fakultas (layout pack menaruh logo setelah NPM); tabel "
                    "Dewan Sidang lima baris (Penguji I-II, Pembimbing I-II, Ketua Sidang) dan nama penguji belum ada di "
                    "data dokumen",
     "proposed_resolution": "Proposal memetakan poin A-E ke Bab 1, F ke Bab 2, G-I ke Bab 3; tanda tangan Dewan Sidang "
                            "disusun berpasangan, nama penguji dan ketua sidang dilengkapi saat cetak"},
]

# =================================================================================================================
# Teknik Komputer (FT-USK-TK) dan D3 Teknik Listrik (FT-USK-D3TL): teks format hampir sama (D3 = revisi TK)
# =================================================================================================================

TK_P22 = "Jenis huruf standar (default) yang digunakan adalah Times New Roman"
TK_P22_SPASI = "Ukuran spasi antar baris adalah 1,5"
TK_P22_MARGIN = "Ukuran margin kiri adalah 4 cm sedangkan margin kanan, atas, dan bawah adalah 3 cm"
TK_P34_BAB = "ukuran huruf 14 pt, kapital dan ditebalkan (bold)"
TK_P34_JUDUL = "kapital dan ditebalkan (bold), spacing after 48pt"
TK_P34_SUB = "Titlecase, ukuran huruf 12 pt, dan ditebalkan (bold)"
TK_P34_ISI = "Style paragraf ini diperuntukkan untuk isi teks paragraf/alinia pada semua isi tugas akhir"
TK_P36_CAP = "Judul Gambar ditulis tepat di bawah gambar dengan format centre"
TK_P36_TAB = "sedangkan untuk judul tabel ditulis di bagian atas dengan posisi teks ditengahkan"
TK_P37_EQ = "Persamaan ditulis menggunakan microsoft equation dengan posisi persamaan di tengah margin"
TK_P40_LAMP = "penomoran menggunakan huruf (abjad) dari A-Z (kapital)"


def tk_rules(notes: dict[str, str], *, citation: tuple, keywords: bool = True) -> dict:
    """Aturan TK v1.0 (halaman PDF TK). D3 TL memakai teks yang sama; halamannya dipetakan lewat D3_PAGE."""
    def p(page):
        return page

    pfx = notes["prefix"]
    tk_text = pfx in ("TK", "FT")  # pedoman Teknik Komputer (prodi TK dan template umum FT); D3 memakai teks revisinya
    rules = {
        "document.language": ("indonesian", p(22), "bila di dalam teks terdapat kata-kata dari bahasa asing",
                              "Naskah berbahasa Indonesia; kata asing dimiringkan"),
        "page.paper_size": ("A4", p(22), "Tugas akhir ditulis pada kertas ukuran A4", None),
        "page.orientation": ("portrait", p(22), "Tugas akhir ditulis pada kertas ukuran A4", "A4 potret"),
        "page.margin_top": (L(3, "cm"), p(22), TK_P22_MARGIN, None),
        "page.margin_bottom": (L(3, "cm"), p(22), TK_P22_MARGIN, None),
        "page.margin_left": (L(4, "cm"), p(22), TK_P22_MARGIN, None),
        "page.margin_right": (L(3, "cm"), p(22), TK_P22_MARGIN, None),
        "typography.font_family": ("TeX Gyre Termes", p(22), TK_P22,
                                   "Times New Roman diganti klon metrik bebas lisensi TeX Gyre Termes (ukuran huruf identik)"),
        "typography.font_size": (L(12, "pt"), p(22), "dengan ukuran huruf 12 points (pts)", None),
        "typography.line_spacing": (1.5, p(22), TK_P22_SPASI, None),
        "paragraph.alignment": ("justify", p(34), TK_P34_ISI, notes["figure_bab"] + ": paragraf rata kiri-kanan"),
        "paragraph.first_line_indent": (L(1.25, "cm"), p(34), TK_P34_ISI,
                                        f"ISU {pfx}-I3: besar indentasi tidak disebut; {notes['figure_bab']} ±1,25 cm"),
        "paragraph.indent_after_heading": (True, p(34), TK_P34_ISI,
                                           f"{notes['figure_bab']}: alinea pertama setelah judul juga menjorok"),
        "paragraph.space_after": (L(12, "pt"), p(34), TK_P34_ISI,
                                  f"{notes['figure_bab']}: \"Spacing after 12 pt\" pada style Normal, Paragraf Baru"),
        "heading.chapter.label_prefix": ("BAB", p(34), "penomoran bab seperti BAB 1 dan seterusnya", None),
        "heading.chapter.number_style": ("arabic", p(34), "penomoran bab seperti BAB 1 dan seterusnya",
                                         None if pfx == "D3TL" else
                                         f"ISU {pfx}-I5: struktur proposal (Bab 2) menulis \"BAB I.\" Romawi; dipakai BAB 1"),
        "heading.chapter.alignment": ("center", p(34), TK_P34_JUDUL, f"{notes['figure_bab']}: penunjuk dan judul bab di tengah"),
        "heading.chapter.font_size": (L(14, "pt"), p(34), TK_P34_BAB, None),
        "heading.chapter.uppercase": (True, p(34), TK_P34_BAB, None),
        "heading.section.font_size": (L(12, "pt"), p(34), TK_P34_SUB, None),
        "heading.section.uppercase": (False, p(34), TK_P34_SUB,
                                      f"ISU {pfx}-I4: teks aturan Titlecase, tetapi contoh menulis \"1.1 LATAR BELAKANG\" kapital; dipakai teks aturan"),
        "heading.numbering_depth": (2, p(34), "sub-bab level 2 seperti (2.1.2 Teori Daya Semu)", None),
        "heading.max_level": (2, p(34), "sub-bab level 2 seperti (2.1.2 Teori Daya Semu)",
                              f"ISU {pfx}-I4: subbab tingkat 2 tidak tebal; layout pack mencetak semua subjudul tebal"),
        "heading.appendix.label_prefix": ("LAMPIRAN", p(40), TK_P40_LAMP, "Contoh: \"LAMPIRAN A\""),
        "heading.appendix.number_style": ("alpha_upper", p(40), TK_P40_LAMP, None),
        "heading.appendix.alignment": ("center", p(40), "Nomor lampiran dan judul lampiran ditulis tulis tepat ditengah halaman",
                                       None),
        "spacing.chapter_number_to_title": (1, p(34), TK_P34_JUDUL, "\"BAB 1\" dan judul bab berurutan"),
        "spacing.chapter_title_after": (5, p(34), TK_P34_JUDUL, "1,5 spasi + 48 pt (≈ 3,5 spasi tunggal)"),
        "spacing.section_before": (1.5, p(34), TK_P34_ISI,
                                   "Ruang sebelum subbab berasal dari spacing after 12 pt paragraf sebelumnya"),
        "spacing.section_after": (1.5, p(34), TK_P34_SUB, f"{notes['figure_bab']}: paragraf langsung di bawah judul subbab"),
        "spacing.subsection_before": (1.5, p(34), TK_P34_ISI, None),
        "spacing.subsection_after": (1.5, p(34), TK_P34_SUB, None),
        "spacing.heading_multiline": (1, p(34), TK_P34_JUDUL,
                                      f"ISU {pfx}-I3: judul lebih dari satu baris tidak diatur; usulan 1 spasi"),
        "spacing.float_before": (1.5, p(36), "usahakan tidak menempatkan gambar atau tabel di bagian tengah halaman",
                                 f"ISU {pfx}-I3: jarak teks–gambar tidak diatur; usulan tanpa ruang tambahan"),
        "spacing.float_after": (1.5, p(36), "usahakan tidak menempatkan gambar atau tabel di bagian tengah halaman",
                                f"ISU {pfx}-I3: usulan tanpa ruang tambahan"),
        "spacing.caption_multiline": (1, p(36), TK_P36_CAP, f"ISU {pfx}-I3: usulan 1 spasi"),
        "spacing.table_content": (1, p(36), TK_P36_TAB, f"ISU {pfx}-I3: usulan 1 spasi"),
        "spacing.abstract": (1, p(30) if keywords else p(22), "Abstrak bahasa Indonesia dan bahasa Inggris ditulis" if keywords
                             else TK_P22_SPASI, f"ISU {pfx}-I3: spasi abstrak tidak disebut; usulan 1 spasi"),
        "spacing.toc": (1, p(31), "Hasil pengaturan TOC akan menghasilkan daftar isi otomatis",
                        f"ISU {pfx}-I3: spasi daftar isi tidak disebut; usulan 1 spasi"),
        "spacing.toc_chapter_gap": (0, p(31), "Hasil pengaturan TOC akan menghasilkan daftar isi otomatis",
                                    f"ISU {pfx}-I3: usulan tanpa baris kosong antarbab"),
        "spacing.quote": (1, p(22), TK_P22_SPASI, f"ISU {pfx}-I3: kutipan panjang tidak diatur; usulan 1 spasi"),
        "spacing.bibliography": (1, p(40), notes["bib_page_quote"], f"ISU {pfx}-I3: usulan 1 spasi"),
        "pagination.front_matter_style": ("roman_lower", p(22), "Format pokok bahasan yang dibahas secara lebih rinci",
                                          f"ISU {pfx}-I2: penomoran halaman tidak diatur; usulan Romawi kecil di bagian awal"),
        "pagination.front_matter_position": ("bottom_center", p(22), "Format pokok bahasan yang dibahas secara lebih rinci",
                                             f"ISU {pfx}-I2: usulan tengah bawah"),
        "pagination.main_matter_style": ("arabic", p(34), TK_P34_ISI, f"ISU {pfx}-I2: usulan angka Arab"),
        "pagination.main_matter_position": ("bottom_center", p(34), TK_P34_ISI,
                                            f"ISU {pfx}-I2: {notes['figure_bab']} memperlihatkan nomor halaman di bawah; usulan tengah bawah"),
        "pagination.footer_distance": (L(1.5, "cm"), p(34), TK_P34_ISI, f"ISU {pfx}-I2: usulan 1,5 cm dari tepi bawah"),
        "caption.figure.label": ("Gambar", p(36), TK_P36_CAP, None),
        "caption.figure.position": ("below", p(36), TK_P36_CAP, None),
        "caption.table.label": ("Tabel", p(36), TK_P36_TAB, None),
        "caption.table.position": ("above", p(36), TK_P36_TAB, None),
        "caption.label_separator": ("space", p(36), TK_P36_CAP, "Contoh: \"Gambar 4.1 Contoh format ...\""),
        "caption.label_bold": (False, p(36), TK_P36_CAP, f"ISU {pfx}-I3: tebal tidaknya label tidak disebut; usulan biasa"),
        "caption.single_line_center": (True, p(36), TK_P36_CAP, None),
        "caption.multiline_hang": (False, p(36), TK_P36_CAP, "Keterangan di tengah tanpa indentasi gantung"),
        "table.note_font_size": (L(10, "pt"), p(36), TK_P36_TAB, f"ISU {pfx}-I3: catatan tabel tidak diatur; usulan 10 pt"),
        "numbering.float_scope": ("per_chapter", p(6), notes["lof_quote"], "Contoh: Gambar 4.1, 4.2 (nomor bab.urut)"),
        "equation.alignment": ("center", p(37), TK_P37_EQ, None),
        "equation.indent": (L(0, "cm"), p(37), TK_P37_EQ, None),
        "equation.numbering_required": (True, p(37), "nomor persamaan di tuliskan paling kanan yang diawali dengan nomor bab", None),
        "lists.toc_title": ("DAFTAR ISI", notes["list_page"], "DAFTAR ISI DAFTAR GAMBAR DAFTAR TABEL", None),
        "lists.lof_title": ("DAFTAR GAMBAR", notes["list_page"], "DAFTAR ISI DAFTAR GAMBAR DAFTAR TABEL", None),
        "lists.lot_title": ("DAFTAR TABEL", notes["list_page"], "DAFTAR ISI DAFTAR GAMBAR DAFTAR TABEL", None),
        "lists.lol_title": ("DAFTAR LAMPIRAN", p(40), TK_P40_LAMP,
                            f"ISU {pfx}-I3: daftar lampiran tidak disebut; hanya tercetak bila ada lampiran"),
        "lists.toc_chapter_page_numbers": (True, p(31), "lengkap dengan nomor halaman dari tiap-tiap bab dan subbab", None),
        "citation.style": citation,
        "citation.language": ("indonesian", p(38) if tk_text else p(25),
                              "sebelum nama pengarang terakhir ditambahkan kata penghubung" if tk_text
                              else "Daftar pustaka berisi sumber bahan bacaan",
                              "Kata penghubung \"dan\"" if tk_text else "ISU D3TL-I3: bahasa istilah sitasi tidak disebut"),
        "citation.parenthetical_conjunction": ("default", p(38) if tk_text else p(25),
                                               "sebelum nama pengarang terakhir ditambahkan kata penghubung" if tk_text
                                               else "Daftar pustaka berisi sumber bahan bacaan", None),
        "bibliography.title": ("DAFTAR PUSTAKA", notes["list_page"], "DAFTAR PUSTAKA LAMPIRAN", None),
        "bibliography.hanging_indent": (L(1.25, "cm"), p(40), notes["bib_page_quote"],
                                        f"ISU {pfx}-I3: indentasi gantung tidak disebut; usulan 1,25 cm"),
        "cover.title_font_size": (L(16, "pt"), notes["cover_page"], notes["cover_quote"], f"{notes['figure_cover']}: 16 pt, tebal, kapital"),
        "cover.doctype_font_size": (L(14, "pt"), notes["cover_page"], notes["cover_quote"], f"{notes['figure_cover']}: 14 pt, tebal, kapital"),
        "cover.purpose_font_size": (L(14, "pt") if tk_text else L(12, "pt"), notes["cover_page"], notes["cover_quote"],
                                    f"{notes['figure_cover']}: " + ("\"Program Studi Teknik Komputer\" 14 pt" if tk_text
                                                                    else "keterangan gelar 12 pt")),
        "cover.name_font_size": (L(14, "pt"), notes["cover_page"], notes["cover_quote"], f"{notes['figure_cover']}: 14 pt, tebal, kapital"),
        "cover.footer_font_size": (L(14, "pt"), notes["cover_page"], notes["cover_quote"], f"{notes['figure_cover']}: 14 pt, tebal, kapital"),
        "cover.title_top_space": (1, notes["cover_page"], notes["cover_quote"], "Judul di baris teratas"),
        "cover.block_gap": (3.5, notes["cover_page"], notes["cover_quote"], f"{notes['figure_cover']}: spacing after 48 pt ≈ 3,5 spasi"),
        "approval.heading_font_size": (L(14, "pt"), notes["approval_page"], notes["approval_quote"], f"{notes['figure_approval']}: 14 pt, tebal"),
        "approval.title_font_size": (L(12, "pt"), notes["approval_page"], notes["approval_quote"],
                                     f"{notes['figure_approval']}: judul ditulis 12 pt pada baris identitas"),
        "approval.by_font_size": (L(12, "pt"), notes["approval_page"], notes["approval_quote"], None),
        "approval.identity_indent": (L(1, "cm"), notes["approval_page"], notes["approval_quote"],
                                     f"{notes['figure_approval']}: blok Nama/NIM, Bidang, Judul menjorok ±1 cm"),
    }
    if keywords:
        rules["abstract.keywords_max"] = (5, p(30), "Tuliskan 5 (lima) kata kunci atau keyword di akhir paragraf abstrak", None)
    return rules


TK_NOTES = {"prefix": "TK", "figure_bab": "Gambar 4.14", "figure_cover": "Gambar 4.2", "figure_approval": "Gambar 4.6",
            "cover_page": 24, "cover_quote": "Format dan contoh halaman judul tugas akhir dapat dilihat pada Gambar",
            "approval_page": 28, "approval_quote": "Format halaman pengesahan skripsi ditunjukkan pada Gambar 4.6",
            "list_page": 18, "bib_page_quote": "Contoh format halaman daftar pustaka dapat dilihat pada Gambar 4.17",
            "lof_quote": "Gambar 4.1 Contoh format halaman judul proposal"}
TK_RULES = tk_rules(TK_NOTES, citation=("ieee", 37, "Format penulisan daftar pustaka mengacu pada format jurnal IEEE", None))

TK_ISSUES = [
    {"code": "TK-I1", "pages": [1, 3], "location": "sampul & Kata Pengantar (PDF 1 & 3)",
     "description": "Buku Pedoman Penulisan Tugas Akhir Prodi Teknik Komputer versi 1.0 (Copyright 2018); belum "
                    "dipastikan apakah sudah ada versi baru. Pedoman D3 Teknik Listrik 2022 adalah revisi dari teks yang sama",
     "proposed_resolution": "Pakai sementara sampai prodi mengonfirmasi; bila ada versi baru, buat pedoman baru"},
    {"code": "TK-I2", "pages": [22, 35], "location": "Bab 4 Format Penulisan (PDF 22-41)",
     "description": "Penomoran halaman (gaya, posisi, jarak) tidak diatur dalam teks pedoman",
     "proposed_resolution": "Usulan: Romawi kecil di bagian awal, angka Arab di isi, keduanya di tengah bawah 1,5 cm dari tepi "
                            "(Gambar 4.14 memperlihatkan nomor di bawah); cocokkan dengan template Word prodi"},
    {"code": "TK-I3", "pages": [22, 30, 31, 34, 36, 40], "location": "Bab 4 Format Penulisan (PDF 22-41)",
     "description": "Tidak diatur tegas: besar indentasi alinea, spasi abstrak/daftar isi/daftar pustaka/kutipan, "
                    "jarak teks dengan gambar/tabel, format keterangan (tebal, spasi), catatan tabel, judul lebih dari "
                    "satu baris, daftar lampiran, indentasi gantung daftar pustaka",
     "proposed_resolution": "Pakai usulan di catatan setiap aturan (diukur dari contoh gambar), lalu sesuaikan dengan "
                            "template Word resmi prodi (komputer.unsyiah.ac.id)"},
    {"code": "TK-I4", "pages": [34, 35], "location": "4.10 Halaman Bab & Gambar 4.14 (PDF 34-35)",
     "description": "Subbab tingkat 1 \"Titlecase\" menurut teks aturan tetapi kapital semua pada contoh (1.1 LATAR "
                    "BELAKANG) dan daftar isi; subbab tingkat 2 tidak tebal, padahal layout pack mencetak semua subjudul tebal",
     "proposed_resolution": "Ikuti teks aturan (Huruf Awal Kapital, tebal); subjudul tidak tebal ditambahkan di versi layout "
                            "pack berikutnya"},
    {"code": "TK-I5", "pages": [13, 18], "location": "Bab 2-3 (PDF 13 & 18)",
     "description": "Struktur proposal menulis \"BAB I.\" (Romawi) dan menyebut pernyataan keaslian, sedangkan skripsi dan "
                    "format penulisan memakai \"BAB 1\"; daftar bagian proposal tidak memuat pernyataan keaslian",
     "proposed_resolution": "Proposal memakai BAB 1 seperti skripsi (satu pedoman satu aturan) dan tanpa pernyataan keaslian"},
    {"code": "TK-I6", "pages": [24, 28, 40], "location": "Gambar 4.2, 4.6 & 4.12 (PDF 24-41)",
     "description": "Belum dapat dibentuk sistem: bulan dan tahun sampul miring; logo di antara NIM dan jurusan (sudah "
                    "sesuai); kalimat pembuka pengesahan sebelum identitas; tabel Tim Penguji (huruf Calibri) dan nama "
                    "penguji belum ada di data dokumen; nomor halaman lampiran A-1, B-1; sampul hardcover hijau tua bertinta emas",
     "proposed_resolution": "Tanda tangan Tim Penguji disusun berpasangan, nama penguji dilengkapi saat cetak; lainnya "
                            "ditampilkan sebagai panduan"},
]

D3_NOTES = {"prefix": "D3TL", "figure_bab": "Gambar 3.9", "figure_cover": "Gambar 3.1", "figure_approval": "Gambar 3.3",
            "cover_page": 15, "cover_quote": "Format dan contoh halaman judul tugas akhir dapat dilihat pada Gambar 3.1",
            "approval_page": 17, "approval_quote": "Format halaman pengesahan skripsi ditunjukkan pada Gambar 3.3",
            "list_page": 11, "bib_page_quote": "Format penulisan halaman daftar pustaka",
            "lof_quote": "Contoh format halaman judul tugas akhir"}
# Halaman PDF pedoman D3 untuk teks yang sama dengan pedoman TK (geseran tidak seragam karena bab dihapus/digabung).
D3_PAGE = {6: 5, 22: 14, 25: 25, 30: 14, 31: 20, 34: 22, 36: 24, 37: 25, 38: 25, 40: 26}


def d3_rules() -> dict:
    rules = tk_rules(D3_NOTES, citation=("authoryear", 25, "Format penulisan daftar pustaka mengacu pada format Harvard Style",
                                            "Harvard = gaya penulis-tahun"), keywords=False)
    out = {}
    for key, (value, page, quote, note) in rules.items():
        page = D3_PAGE.get(page, page)
        out[key] = (value, page, quote, note.replace("ISU TK-", "ISU D3TL-") if note else note)
    # Kutipan yang teksnya berbeda di pedoman D3
    out["numbering.float_scope"] = ("per_chapter", 5, "Gambar 3.1 Contoh format halaman judul tugas akhir",
                                    "Contoh: Gambar 3.1, 3.2 (nomor bab.urut)")
    out["heading.chapter.number_style"] = ("arabic", 22, "penomoran bab seperti BAB 1 dan seterusnya", None)
    out["spacing.abstract"] = (1, 14, TK_P22_SPASI,
                               "Pedoman D3 tidak memuat abstrak di susunan laporan; nilai hanya untuk kelengkapan aturan")
    out["heading.appendix.alignment"] = ("center", 26, "Nomor lampiran dan judul lampiran ditulis tulis tepat ditengah halaman",
                                         None)
    return out


D3_RULES = d3_rules()

D3_ISSUES = [
    {"code": "D3TL-I1", "pages": [1, 2], "location": "sampul & Kata Pengantar (PDF 1-2)",
     "description": "Panduan Penulisan Laporan Tugas Akhir D3 Teknik Listrik v2 (1 Februari 2022) adalah revisi pedoman "
                    "Teknik Komputer v1.0; beberapa rujukan silang masih menunjuk penomoran lama (mis. \"subbab 4.1.2\", "
                    "\"Gambar 4.18\") dan daftar isi masih memuat Bab Struktur Proposal yang sudah dihapus",
     "proposed_resolution": "Pakai isi bab yang ada; rujukan silang lama diabaikan"},
    {"code": "D3TL-I2", "pages": [14, 22], "location": "Bab 3 Format Penulisan (PDF 14-27)",
     "description": "Penomoran halaman (gaya, posisi, jarak) tidak diatur dalam teks pedoman",
     "proposed_resolution": "Usulan sama dengan Teknik Komputer: Romawi kecil di bagian awal, angka Arab di isi, tengah bawah"},
    {"code": "D3TL-I3", "pages": [14, 20, 22, 24, 25, 26], "location": "Bab 3 Format Penulisan (PDF 14-27)",
     "description": "Tidak diatur tegas: besar indentasi alinea, spasi daftar isi/daftar pustaka/kutipan, jarak teks "
                    "dengan gambar/tabel, format keterangan, catatan tabel, daftar lampiran, indentasi gantung, rincian "
                    "gaya Harvard (bahasa istilah sitasi)",
     "proposed_resolution": "Pakai usulan di catatan setiap aturan, lalu sesuaikan dengan template Word prodi D3 Teknik Listrik"},
    {"code": "D3TL-I4", "pages": [22, 23], "location": "3.7 Halaman Bab & Gambar 3.9 (PDF 22-23)",
     "description": "Subbab tingkat 1 \"Titlecase\" menurut teks aturan tetapi \"1.1 LATAR BELAKANG\" kapital pada contoh; "
                    "subbab tingkat 2 tidak tebal",
     "proposed_resolution": "Ikuti teks aturan (Huruf Awal Kapital, tebal)"},
    {"code": "D3TL-I5", "pages": [11, 14], "location": "Bab 2 & Bab 3 (PDF 11 & 14)",
     "description": "Susunan laporan (Bab 2) tidak memuat abstrak, persembahan, pernyataan keaslian, maupun riwayat hidup, "
                    "tetapi daftar Format Penulisan (Bab 3) menyebut Abstrak dan Daftar Riwayat Hidup",
     "proposed_resolution": "Ikuti susunan laporan Bab 2; abstrak dan riwayat hidup disediakan sebagai bagian opsional"},
    {"code": "D3TL-I6", "pages": [15, 17], "location": "Gambar 3.1 & 3.3 (PDF 15 & 17)",
     "description": "Belum dapat dibentuk sistem: logo di antara keterangan gelar dan \"Oleh:\" (layout pack menaruh logo "
                    "setelah NIM); judul sampul huruf 90% berkerning; kalimat pembuka pengesahan sebelum identitas; tabel "
                    "Tim Penguji dan nama penguji belum ada di data dokumen; jenis dokumen D3 belum ada di skema (dipakai "
                    "undergraduate_thesis, varian laporan_ta_d3)",
     "proposed_resolution": "Tanda tangan Tim Penguji disusun berpasangan, nama penguji dilengkapi saat cetak"},
]

# =================================================================================================================
# Teknik Mesin (FT-USK-TM)
# =================================================================================================================

TM_P36_HURUF = "Laporan ditulis dengan komputer menggunakan huruf Times New Roman"
TM_P37_HAL = "Nomor-nomor halaman ini di tempatkan dibagian kanan atas, 3 spasi diatas margin atas"
TM_P37_BAB = "seluruhnya diketik dengan huruf besar (kapital) tanpa diberi garis bawah"
TM_P37_PASAL = "Setiap huruf pertama dari kata-kata pasal, kecuali kata penghubung"
TM_P41_TAB = "Setiap tabel diberi nomor tabel dan nama/ judul tabel yang dituliskan di atas tabel"
TM_P42_GBR = "Setiap gambar atau grafik yang tertera dalam suatu paragraf/bab diberi nomor dan nama"

TM_RULES = {
    "document.language": ("indonesian", 35, "Penggunaan bahasa Indonesia dalam menulis laporan", None),
    "page.paper_size": ("A4", 36, "Buku laporan Final, setelah dicetak berukuran A4", None),
    "page.orientation": ("portrait", 36, "Buku laporan Final, setelah dicetak berukuran A4", "A4 potret"),
    "page.margin_top": (L(4, "cm"), 36, "Margin atas = 4 cm (bila ada judul bab, 5 cm)", None),
    "page.chapter_margin_top": (L(5, "cm"), 36, "Margin atas = 4 cm (bila ada judul bab, 5 cm)",
                                "Halaman bertajuk (judul bab dan lembaran pembukaan/penutup) 5 cm"),
    "page.margin_bottom": (L(3, "cm"), 36, "Margin bawah = 3 cm", None),
    "page.margin_left": (L(4, "cm"), 36, "Margin kiri = 4 cm", None),
    "page.margin_right": (L(3, "cm"), 36, "Margin kanan = 3 cm", None),
    "typography.font_family": ("TeX Gyre Termes", 36, TM_P36_HURUF,
                               "Times New Roman diganti klon metrik bebas lisensi TeX Gyre Termes (ukuran huruf identik)"),
    "typography.font_size": (L(12, "pt"), 36, "Ukuran huruf 12", None),
    "typography.line_spacing": (1.5, 36, "Jarak antara baris isi tulisan 1,5 spasi", None),
    "paragraph.alignment": ("justify", 38, "Pengetikan alenia ini harus rata kiri dan rata kanan (justify)", None),
    "paragraph.first_line_indent": (KETUKAN_7, 38, "Alenia baru atau paragraf baru diketik setelah ketukan ketujuh dari margin kiri",
                                    "7 ketukan mesin ketik (pica) = 0,7 inci = 1,78 cm"),
    "paragraph.indent_after_heading": (True, 38, "Alenia baru atau paragraf baru diketik setelah ketukan ketujuh dari margin kiri",
                                       None),
    "paragraph.space_after": (L(0, "pt"), 36, "Jarak antara baris isi tulisan 1,5 spasi", "Tanpa ruang antarparagraf"),
    "heading.chapter.label_prefix": ("BAB", 34, "Bab I Pendahuluan", None),
    "heading.chapter.number_style": ("roman_upper", 37, "Nomor bab ditulis dengan angka Romawi besar", None),
    "heading.chapter.alignment": ("center", 37, "ditempatkan ditengah-tengah atas", None),
    "heading.chapter.font_size": (L(12, "pt"), 36, "Ukuran huruf 12",
                                  "ISU TM-I4: ukuran judul bab tidak disebut; usulan 12 pt tebal"),
    "heading.chapter.uppercase": (True, 37, TM_P37_BAB, None),
    "heading.section.font_size": (L(12, "pt"), 36, "Ukuran huruf 12", "ISU TM-I4: tebal/ukuran judul pasal tidak disebut; usulan 12 pt tebal"),
    "heading.section.uppercase": (False, 37, TM_P37_PASAL,
                                  "Pasal Huruf Awal Kapital; ISU TM-I4: subpasal hanya huruf awal kapital belum dapat dibedakan"),
    "heading.numbering_depth": (2, 37, "Setiap pasal selanjutnya hanya dapat dibagi sekali lagi kedalam subpasal", None),
    "heading.max_level": (2, 37, "Setiap pasal selanjutnya hanya dapat dibagi sekali lagi kedalam subpasal", None),
    "heading.appendix.label_prefix": ("Lampiran", 43, "Lampiran/appendik dipisahkan letaknya dalam tiga kelompok",
                                      "Contoh: \"Lampiran C. Perhitungan\""),
    "heading.appendix.number_style": ("alpha_upper", 43, "Lampiran/appendik dipisahkan letaknya dalam tiga kelompok",
                                      "ISU TM-I5: kelompok tetap a = Gambar, b = Tabel, c = Perhitungan; sistem menomori A, B, C berurutan"),
    "heading.appendix.alignment": ("left", 44, "Lampiran C. Perhitungan C.1 Perhitungan kecepatan jalan", "Contoh: rata kiri"),
    "spacing.chapter_number_to_title": (1.5, 36, "Jarak antara baris isi tulisan 1,5 spasi",
                                        "ISU TM-I4: jarak nomor bab–judul tidak disebut; usulan 1,5 spasi"),
    "spacing.chapter_title_after": (4.5, 36, "Jarak antara isi dengan judul bab sebesar 4,5 spasi", None),
    "spacing.section_before": (3, 36, "jarak antara isi bab dengan judul pasal 3 spasi", None),
    "spacing.section_after": (3, 36, "jarak antara judul pasal dengan isi tulisan 3 spasi", None),
    "spacing.subsection_before": (3, 36, "jarak antara isi bab dengan judul pasal 3 spasi",
                                  "Ketentuan subpasal sama dengan pasal (4.3.6)"),
    "spacing.subsection_after": (3, 36, "jarak antara judul pasal dengan isi tulisan 3 spasi", None),
    "spacing.heading_multiline": (1.5, 37, "baris berikutnya diketik berjarak satu setengah spasi", None),
    "spacing.float_before": (3, 36, "Jarak antara isi tulisan dengan judul tabel 3 spasi", None),
    "spacing.float_after": (3, 36, "Jarak antara isi tulisan dengan judul tabel 3 spasi",
                            "Disamakan dengan jarak sebelum tabel"),
    "spacing.caption_multiline": (1, 41, TM_P41_TAB, "ISU TM-I4: tidak diatur; usulan 1 spasi"),
    "spacing.table_content": (1, 41, TM_P41_TAB, "ISU TM-I4: tidak diatur; usulan 1 spasi"),
    "spacing.abstract": (1, 28, "tidak melebihi satu halaman, dan diketik berjarak satu spasi", None),
    "spacing.toc": (1.5, 50, "Lampiran 6 Contoh Lembaran Daftar Isi", "ISU TM-I4: spasi daftar isi tidak disebut; usulan 1,5 spasi"),
    "spacing.toc_chapter_gap": (0, 50, "Lampiran 6 Contoh Lembaran Daftar Isi", "ISU TM-I4: usulan tanpa baris kosong antarbab"),
    "spacing.quote": (1, 36, "Jarak spasi baris bervariasi menurut kedudukannya",
                      "ISU TM-I4: kutipan panjang tidak diatur; usulan 1 spasi"),
    "spacing.bibliography": (1, 39, "Daftar kepustakaan disusun menurut urutan terdahulu disebutkan di dalam text",
                             "ISU TM-I4: spasi daftar kepustakaan tidak diatur; usulan 1 spasi"),
    "pagination.front_matter_style": ("roman_lower", 34, "diberi nomor halaman angka romawi kecil", None),
    "pagination.front_matter_position": ("bottom_center", 36, "terletak pada bagian bawah ditengah-tengah halaman", None),
    "pagination.main_matter_style": ("arabic", 37, "Seluruh bagian pokok dan penutup laporan diberi nomor halaman", None),
    "pagination.main_matter_position": ("top_right", 37, TM_P37_HAL,
                                        "ISU TM-I3: proposal (hlm. 6) bernomor di tengah bawah"),
    "pagination.chapter_page_position": ("bottom_center", 37, "halaman pembukaan/bab ditempatkan ditengah-tengah bawah",
                                         "Halaman bertajuk bab bernomor di tengah bawah"),
    "pagination.footer_distance": (L(1.5, "cm"), 37, "3 spasi dibawah margin bawah",
                                   "3 spasi (≈1,5 cm) di bawah margin; dihitung dari tepi bawah kertas = 1,5 cm"),
    "caption.figure.label": ("Gambar", 42, TM_P42_GBR, None),
    "caption.figure.position": ("below", 42, "diberi nomor dan nama yang ditempatkan dibagian bawahnya", None),
    "caption.table.label": ("Tabel", 41, TM_P41_TAB, None),
    "caption.table.position": ("above", 41, TM_P41_TAB, None),
    "caption.label_separator": ("space", 41, "Tabel 2.1 Harga koefisien gesek pada sambungan pipa", None),
    "caption.label_bold": (False, 41, TM_P41_TAB, "ISU TM-I4: tidak diatur; usulan biasa"),
    "caption.single_line_center": (True, 41, TM_P41_TAB, "ISU TM-I4: usulan di tengah"),
    "caption.multiline_hang": (True, 41, TM_P41_TAB, "ISU TM-I4: usulan baris kedua menggantung"),
    "table.note_font_size": (L(10, "pt"), 42, "harus diberi nama sumber disebelah kiri bawah tabel",
                             "ISU TM-I4: ukuran keterangan sumber tidak diatur; usulan 10 pt"),
    "numbering.float_scope": ("per_chapter", 41, "1 adalah nomor urut dalam bab itu", None),
    "equation.alignment": ("center", 38, "Q = h . A. Δt", "Contoh: persamaan bernomor (2.1) di kanan"),
    "equation.indent": (L(0, "cm"), 38, "Q = h . A. Δt", None),
    "equation.numbering_required": (True, 38, "Q = h . A. Δt", "Contoh: (2.1)"),
    "lists.toc_title": ("DAFTAR ISI", 34, "Lembaran daftar isi (halaman vi dan seterusnya)", None),
    "lists.lof_title": ("DAFTAR GAMBAR", 34, "Lembaran daftar gambar", None),
    "lists.lot_title": ("DAFTAR TABEL", 34, "Lembaran daftar tabel", None),
    "lists.lol_title": ("DAFTAR LAMPIRAN", 34, "Lembaran daftar lampiran", None),
    "lists.toc_chapter_page_numbers": (True, 50, "Lampiran 6 Contoh Lembaran Daftar Isi", None),
    "citation.style": ("ieee", 38, "Kutipan kepustakaan dianjurkan menggunakan sistem penomoran dalam kotak (bracket)",
                       "ISU TM-I6: nomor urut kemunculan seperti IEEE; susunan entri pedoman (nama, tahun, judul) berbeda dari IEEE"),
    "citation.language": ("english", 39, "diikuti dengan menulis kata ”et al”", "Istilah \"et al\""),
    "citation.parenthetical_conjunction": ("default", 39, "Apabila terdapat dua orang pengarang buku", None),
    "bibliography.title": ("DAFTAR KEPUSTAKAAN", 35, "Daftar kepustakaan ( Penjelasan disajikan dalam pasal 4.4)", None),
    "bibliography.hanging_indent": (L(0.7, "cm"), 40, "Contoh daftar kepustakaan",
                                    "ISU TM-I4: tidak diatur; usulan 0,7 cm (selebar nomor [n])"),
    "abstract.max_words": (300, 28, "sebanyak- banyaknya antara 250-300 kata", "Minimal 250 kata belum diperiksa sistem"),
    "cover.title_font_size": (L(16, "pt"), 46, "Lampiran 2 Contoh Lembaran Judul", "Lampiran 2: judul 16 pt, tebal, kapital"),
    "cover.doctype_font_size": (L(14, "pt"), 46, "Lampiran 2 Contoh Lembaran Judul", "Lampiran 2: \"TUGAS AKHIR\" 14 pt, tebal, kapital"),
    "cover.purpose_font_size": (L(12, "pt"), 46, "Lampiran 2 Contoh Lembaran Judul", "Lampiran 2: keterangan gelar 12 pt tebal"),
    "cover.name_font_size": (L(12, "pt"), 46, "Lampiran 2 Contoh Lembaran Judul", "Lampiran 2: nama dan NIM 12 pt"),
    "cover.footer_font_size": (L(14, "pt"), 46, "Lampiran 2 Contoh Lembaran Judul", "Lampiran 2: blok institusi 14 pt, tebal, kapital"),
    "cover.title_top_space": (3, 46, "Lampiran 2 Contoh Lembaran Judul", "Lampiran 2: 3 kait spasi 1 dari margin atas"),
    "cover.block_gap": (4, 46, "Lampiran 2 Contoh Lembaran Judul", "Lampiran 2: jarak antarblok 3-7 kait spasi 1; usulan 4"),
    "approval.heading_font_size": (L(14, "pt"), 48, "Lampiran 4 Contoh Lembaran Pengesahan", "Lampiran 4: 14 pt, tebal, kapital"),
    "approval.title_font_size": (L(12, "pt"), 48, "Lampiran 4 Contoh Lembaran Pengesahan", "Lampiran 4: judul di dalam kalimat, 12 pt"),
    "approval.by_font_size": (L(12, "pt"), 48, "Lampiran 4 Contoh Lembaran Pengesahan", None),
    "approval.identity_indent": (L(2.5, "cm"), 48, "Lampiran 4 Contoh Lembaran Pengesahan",
                                 "Lampiran 4: blok Nama/Nim/Program Studi/Bidang menjorok ±2,5 cm"),
}

TM_ISSUES = [
    {"code": "TM-I1", "pages": [1, 3], "location": "sampul & Kata Pengantar (PDF 1 & 3)",
     "description": "Buku Panduan Penulisan Proposal Tugas Akhir dan Tugas Akhir Prodi Teknik Mesin (September 2020) "
                    "tanpa nomor keputusan; sebagian teks masih dari panduan 2010 (mis. contoh \"dunia kontruksi\", "
                    "\"Biaya Operasi Kendaraan\")",
     "proposed_resolution": "Pakai sementara sampai prodi mengonfirmasi"},
    {"code": "TM-I2", "pages": [34, 47], "location": "4.1.1 Bagian pembukaan & Lampiran 3 (PDF 34 & 47)",
     "description": "Lembaran Tugas (halaman ii) adalah formulir yang diterbitkan prodi dan ditandatangani; sistem belum "
                    "dapat membuatnya",
     "proposed_resolution": "Mahasiswa menyisipkan Lembaran Tugas hasil pindai saat mencetak; nomor halaman iii pada lembaran "
                            "pengesahan bergeser menjadi ii"},
    {"code": "TM-I3", "pages": [6, 36, 37], "location": "3a Format proposal & 4.3.2-4.3.4 (PDF 6, 36-37)",
     "description": "Halaman bertajuk bab bermargin atas 5 cm dan bernomor di tengah bawah, halaman lain bernomor di kanan "
                    "atas; keduanya dibentuk layout pack 0.3.0. Proposal (hlm. 6) bernomor di tengah bawah, tetapi satu "
                    "pedoman memakai satu set aturan, sehingga proposal ikut aturan tugas akhir",
     "proposed_resolution": "Terima proposal mengikuti aturan tugas akhir, atau catat ketentuan proposal sebagai pedoman "
                            "terpisah"},
    {"code": "TM-I4", "pages": [36, 37, 41, 50], "location": "Bab IV (PDF 34-44)",
     "description": "Tidak diatur tegas: ukuran dan tebal judul bab/pasal, jarak nomor bab dengan judul, format keterangan "
                    "tabel/gambar, spasi tabel/daftar isi/daftar kepustakaan/kutipan, indentasi gantung; subpasal hanya "
                    "huruf awal kapital tidak dapat dibedakan dari pasal",
     "proposed_resolution": "Pakai usulan di catatan setiap aturan, lalu sesuaikan dengan contoh TGA Teknik Mesin yang diterima"},
    {"code": "TM-I5", "pages": [43], "location": "4.7 Penyusunan Lampiran (PDF 43)",
     "description": "Lampiran dikelompokkan tetap: a = Gambar/grafik, b = Tabel, c = Perhitungan; sistem menomori lampiran "
                    "A, B, C berurutan",
     "proposed_resolution": "Mahasiswa mengurutkan lampiran sesuai kelompok (gambar, tabel, perhitungan)"},
    {"code": "TM-I6", "pages": [38, 39, 40, 46, 48], "location": "4.3.8-4.4 & Lampiran 2-4 (PDF 38-48)",
     "description": "Belum dapat dibentuk sistem: susunan entri daftar kepustakaan (nama, tahun, judul, penerbit) berbeda "
                    "dari IEEE; sampul diawali logo lalu \"TUGAS AKHIR\" di atas judul (layout pack: judul, jenis "
                    "dokumen, ..., logo setelah NIM); \"Bidang\" keahlian belum ada di data dokumen; bingkai gambar",
     "proposed_resolution": "Gaya IEEE dipakai sementara (nomor urut kemunculan sama); susunan sampul ditambahkan di versi "
                            "layout pack berikutnya; Bidang diisi saat cetak"},
]


# =================================================================================================================
# Bagian struktur bersama
# =================================================================================================================


def ref(page: int, quote: str) -> dict:
    return {"page": page, "quote": quote}


def title_page(doc_type, purpose, by_label, lines, src, *, requires=("title", "author", "student_id", "degree", "year"),
               logo_width="3.86cm"):
    return {"key": "title_page", "kind": "generated", "source": "title_page", "required": True, "toc_title": None,
            "hide_page_number": True, "requires_metadata": list(requires),
            "params": {"doc_type": doc_type, "purpose": purpose, "by_label": by_label, "logo_asset": "logo",
                       "logo_width": logo_width, "institution_lines": lines},
            "source_ref": src}


def approval(heading, toc_title, by_label, identity, approve, sig1, ack, sig2, footer, src, requires):
    params = {"heading": heading, "by_label": by_label, "identity": identity, "approve_label": approve,
              "signatures_1": sig1, "acknowledge_label": ack, "footer": footer, "line_spacing": "1"}
    if sig2:
        params["signatures_2"] = sig2
    return {"key": "approval_page", "kind": "generated", "source": "approval_page", "required": True,
            "toc_title": toc_title, "hide_page_number": True, "requires_metadata": requires, "params": params,
            "source_ref": src}


def statement(title, toc_title, intro, identity, paragraphs, src, place="Banda Aceh, {signed_date}", closing=""):
    return {"key": "originality_statement", "kind": "generated", "source": "statement", "required": True,
            "title": title, "toc_title": toc_title, "requires_metadata": ["author", "student_id", "title"],
            "params": {"intro": intro, "identity": identity, "paragraphs": paragraphs, "place_date": place,
                       "closing_label": closing, "signer_name": "{author}", "signer_id": "NIM {student_id}",
                       "identity_line_spacing": "body"},
            "source_ref": src}


def text(key, title, render_as, src, *, required=True, toc_title=None, **extra):
    item = {"key": key, "kind": "editable", "render_as": render_as, "title": title, "title_locked": True,
            "toc_title": toc_title or title, "required": required, "min": 1 if required else 0, "max": 1, **extra}
    item["source_ref"] = src
    return item


def abstract(key, title, toc_title, src, kw_field, kw_label, required=True):
    return text(key, title, "abstract", src, required=required, toc_title=toc_title,
                requires_metadata=[kw_field] if required else [],
                params={"keywords_field": kw_field, "keywords_label": kw_label, "keywords_label_style": "bold"})


def lists(titles, srcs, *, lol=True):
    out = [{"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": titles[0], "source_ref": srcs[0]},
           {"key": "lof", "kind": "generated", "source": "list_of_figures", "toc_title": titles[1], "min_items": 1,
            "source_ref": srcs[1]},
           {"key": "lot", "kind": "generated", "source": "list_of_tables", "toc_title": titles[2], "min_items": 1,
            "source_ref": srcs[2]}]
    if lol:
        out.append({"key": "loa", "kind": "generated", "source": "list_of_appendices", "toc_title": titles[3],
                    "min_items": 1, "source_ref": srcs[3]})
    return out


def chapter(n, title, src, headings=None, *, locked=True):
    item = {"key": f"chapter_{n}", "kind": "editable", "render_as": "chapter", "title": title, "title_locked": locked,
            "required": True, "min": 1, "max": 1}
    if headings:
        item["default_headings"] = headings
    item["source_ref"] = src
    return item


def bibliography(toc_title, src):
    return {"key": "bibliography", "kind": "generated", "source": "bibliography", "required": True,
            "toc_title": toc_title, "source_ref": src}


def appendix(toc_title, src):
    return {"key": "appendix", "kind": "editable", "render_as": "appendix", "toc_title": toc_title, "repeatable": True,
            "min": 0, "max": None, "source_ref": src}


# --- Teknik Industri -----------------------------------------------------------------------------------------------
TI_LINES = ["(Program Studi Teknik Industri)", "FAKULTAS TEKNIK", "UNIVERSITAS SYIAH KUALA", "{month} {year}"]
TI_PURPOSE = "Karya tulis sebagai salah satu syarat\nuntuk memperoleh gelar {degree}\ndari Universitas Syiah Kuala"
# Judul tidak diulang di baris identitas: layout pack selalu mencetak judul di kepala halaman pengesahan
TI_IDENT = ["Nama|{author}", "NPM|{student_id}"]
TI_PENDAHULUAN = ["Latar Belakang", "Rumusan Masalah", "Tujuan Penelitian", "Manfaat Penelitian", "Ruang Lingkup Penelitian",
                  "Sistematika Penulisan"]
TI_LIST_SRC = [ref(34, "Penulisan daftar isi harus menggunakan Table of Content (ToC)"),
               ref(38, "Daftar Gambar dan Tabel Sama halnya dengan daftar isi"),
               ref(38, "Daftar Gambar dan Tabel Sama halnya dengan daftar isi"),
               ref(28, "Lampirkan dokumen-dokumen penting yang berhubungan dengan penelitian")]

TI_SKRIPSI = [
    title_page("SKRIPSI", TI_PURPOSE, "Oleh", TI_LINES, ref(31, "Format halaman judul laporan tugas akhir"),
               requires=("title", "author", "student_id", "degree", "month", "year")),
    approval("Pengesahan", "Halaman Pengesahan", "SKRIPSI", ["Nama|{author}", "NPM|{student_id}", "Tanggal Sidang|{passed_date}"],
             "Telah dipertahankan di hadapan dewan sidang dan diterima sebagai salah satu\nsyarat untuk memperoleh gelar "
             "{degree} dari Program Studi\n{study_program} Universitas Syiah Kuala\nDewan Sidang,",
             ["Pembimbing I (Utama),|{supervisors.0.name}|NIP. {supervisors.0.nip}",
              "Pembimbing II (Pendamping),|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
             "", ["Penguji I (Ketua Penguji),||NIP.", "Penguji II (Anggota),||NIP."],
             ["Mengetahui,", "Koordinator Program Studi", NBSP, NBSP, "{program_coordinator.name}", "NIP. {program_coordinator.nip}"],
             ref(34, "Format lembar pengesahan laporan tugas akhir(cetak)"),
             ["title", "author", "student_id", "degree", "study_program", "supervisors.0.name", "program_coordinator.name"]),
    statement("Pernyataan Keaslian Skripsi", "Pernyataan Keaslian Tugas Akhir", "Saya yang bertanda tangan di bawah ini:",
              ["Nama|{author}", "NPM|{student_id}", "Bidang|", "Judul Tugas Akhir|{title}"],
              ["Menyatakan bahwa laporan skripsi ini merupakan hasil karya sendiri, tidak menjiplak dan tidak menyadur "
               "hasil karya orang lain (plagiat), kecuali bagian yang sumber informasinya dicantumkan sesuai aturan yang "
               "berlaku. Bila ditemukan hal-hal yang tidak sesuai dengan isi pernyataan ini, saya bersedia menerima "
               "konsekuensi akademis yang diberikan oleh Prodi Teknik Industri, Fakultas Teknik, Universitas Syiah Kuala.",
               "Demikian surat pernyataan ini saya buat dengan sebenar-benarnya."],
              ref(35, "Halaman pernyataan keaslian skripsi (cetak)")),
    text("foreword", "Kata Pengantar", "unnumbered_chapter", ref(29, "Kata pengantar cukup satu halaman saja dan tidak perlu ditanda tangan")),
    text("dedication", "Persembahan", "unnumbered_chapter", ref(30, "Halaman ini sifatnya opsional (jika ada)"), required=False),
    abstract("abstract_id", "Abstrak", "Abstrak", ref(32, "Abstrak dan Abstract Bagian ini merupakan bagian"), "keywords_id",
             "Kata kunci:"),
    abstract("abstract_en", "Abstract", "Abstract", ref(32, "Abstrak dan Abstract Bagian ini merupakan bagian"), "keywords_en",
             "Keywords:"),
    *lists(["Daftar Isi", "Daftar Gambar", "Daftar Tabel", "Daftar Lampiran"], TI_LIST_SRC),
    text("abbreviations", "Daftar Simbol dan Singkatan", "unnumbered_chapter",
         ref(38, "Simbol atau singkatan yang penting dalam laporan harus dicantumkan"), required=False),
    chapter(1, "Pendahuluan", ref(30, "Bab 1 Pendahuluan 1.1 Latar Belakang"), TI_PENDAHULUAN),
    chapter(2, "Landasan Teori", ref(30, "Bab 2 Landasan Teori")),
    chapter(3, "Metode Penelitian", ref(30, "Bab 3 Metode Penelitian")),
    chapter(4, "Hasil dan Pembahasan", ref(30, "Bab 4 Hasil dan Pembahasan")),
    chapter(5, "Kesimpulan dan Saran", ref(30, "Bab 5 Kesimpulan dan Saran"), ["Kesimpulan", "Saran"]),
    bibliography("Daftar Pustaka", ref(42, "Daftar pustaka ditulis menggunakan format APA")),
    appendix("Lampiran", ref(28, "Lampirkan dokumen-dokumen penting yang berhubungan dengan penelitian")),
]

TI_PROPOSAL = [
    title_page("Proposal Tugas Akhir", "", "Oleh", TI_LINES, ref(25, "Format halaman judul proposal tugas akhir"),
               requires=("title", "author", "student_id", "month", "year")),
    approval("Pengesahan", "Halaman Pengesahan", "", TI_IDENT,
             "Telah disetujui oleh Dosen Pembimbing untuk diseminarkan dalam seminar proposal\ntugas akhir di Prodi "
             "Teknik Industri, Fakultas Teknik Universitas Syiah Kuala.\nDarussalam, {approved_date}",
             ["Dosen Pembimbing I|{supervisors.0.name}|NIP. {supervisors.0.nip}",
              "Dosen Pembimbing II|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
             "Mengetahui,", ["Koordinator Tugas Akhir||NIP."], [], ref(26, "Format halaman pengesahan proposal"),
             ["title", "author", "student_id", "supervisors.0.name"]),
    {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "Daftar Isi",
     "source_ref": ref(24, "Halaman Judul Halaman Pengesahan A. Latar Belakang")},
    chapter(1, "Pendahuluan", ref(24, "A. Latar Belakang B. Rumusan Masalah C. Tujuan Penelitian"),
            ["Latar Belakang", "Rumusan Masalah", "Tujuan Penelitian", "Luaran yang Diharapkan", "Ruang Lingkup Penelitian"]),
    chapter(2, "Landasan Teori", ref(24, "F. Landasan Teori")),
    chapter(3, "Metode Penelitian", ref(24, "G. Metode Penelitian H. Data Penelitian I. Jadwal Penelitian"),
            ["Metode Penelitian", "Data Penelitian", "Jadwal Penelitian"]),
    bibliography("Daftar Pustaka", ref(24, "J. Daftar Pustaka")),
    appendix("Lampiran", ref(28, "Khusus untuk proposal, wajib melampirkan journal review")),
]

# --- Teknik Komputer -----------------------------------------------------------------------------------------------
TK_LINES = ["JURUSAN TEKNIK ELEKTRO DAN KOMPUTER", "FAKULTAS TEKNIK UNIVERSITAS SYIAH KUALA", "DARUSSALAM, BANDA ACEH",
            "{month} {year}"]
TK_PENDAHULUAN = ["Latar Belakang", "Rumusan Masalah", "Batasan Masalah", "Tujuan Penelitian", "Manfaat Penelitian",
                  "Sistematika Penulisan"]
TK_LIST_SRC = [ref(30, "Penulisan daftar isi harus menggunakan Table of Content (TOC)"),
               ref(33, "Gambar 4.11 Format penulisan daftar gambar"), ref(33, "Gambar 4.12 Format penulisan daftar tabel"),
               ref(40, "Halaman lampiran diposisikan setelah halaman daftar pustaka")]
TK_APPROVAL = approval(
    "PENGESAHAN SKRIPSI", "Halaman Pengesahan", "", ["Nama/NIM|{author}/{student_id}", "Bidang|"],
    "Telah disidangkan dihadapan Tim Penguji Ujian Skripsi Jurusan Teknik Elektro,\nFakultas Teknik, Universitas Syiah "
    "Kuala, pada {passed_date},\ndan dinyatakan LULUS.\nTim Penguji:",
    ["Ketua Sidang/Penguji,||", "Anggota/Penguji,||"], "",
    ["Pembimbing I,|{supervisors.0.name}|", "Pembimbing II,|{supervisors.1.name}|"],
    ["Banda Aceh, {approved_date}", "Mengesahkan,", "Ketua Jurusan Teknik Elektro,", NBSP, NBSP, DOTS, "NIP."],
    ref(28, "Format halaman pengesahan skripsi ditunjukkan pada Gambar 4.6"),
    ["title", "author", "student_id", "supervisors.0.name"])

TK_SKRIPSI = [
    title_page("SKRIPSI", "Program Studi\n{study_program}", "Diajukan Oleh", TK_LINES,
               ref(24, "Format dan contoh halaman judul tugas akhir dapat dilihat pada Gambar"),
               requires=("title", "author", "student_id", "study_program", "month", "year")),
    statement("PERNYATAAN KEASLIAN SKRIPSI", "PERNYATAAN KEASLIAN SKRIPSI", "", [],
              ["Saya menyatakan dengan sesungguhnya tugas akhir dengan judul \u201c{title}\u201d bukan merupakan tiruan atau "
               "duplikasi dari tugas akhir atau karya ilmiah yang telah dipublikasi pihak lain, kecuali bagian yang sumber "
               "informasinya dicantumkan sebagaimana mestinya. Bila ditemukan hal-hal yang tidak sesuai dengan isi "
               "pernyataan ini, saya menerima dan menghormati segala konsekuensi akademis yang diberikan Jurusan Teknik "
               "Elektro dan Fakultas Teknik, Universitas Syiah Kuala."],
              ref(26, "Lembar pernyataan keaslian tugas akhir (skripsi) berikut dengan format")),
    TK_APPROVAL,
    text("foreword", "KATA PENGANTAR", "unnumbered_chapter", ref(29, "Isi kata pengantar pada contoh Gambar 4.7")),
    text("dedication", "PERSEMBAHAN", "unnumbered_chapter", ref(20, "Lembar ini adalah halaman opsional"), required=False),
    abstract("abstract_id", "ABSTRAK", "ABSTRAK", ref(19, "Abstrak ditulis dalam bahasa Indonesia dan bahasa Inggris"),
             "keywords_id", "Kata kunci:"),
    abstract("abstract_en", "ABSTRACT", "ABSTRACT", ref(19, "Abstrak ditulis dalam bahasa Indonesia dan bahasa Inggris"),
             "keywords_en", "Keywords:"),
    *lists(["DAFTAR ISI", "DAFTAR GAMBAR", "DAFTAR TABEL", "DAFTAR LAMPIRAN"], TK_LIST_SRC),
    text("abbreviations", "DAFTAR SINGKATAN", "unnumbered_chapter",
         ref(33, "Singkatan yang mengandung arti penting dalam penelitian dicantumkan"), required=False),
    chapter(1, "PENDAHULUAN", ref(18, "BAB 1 PENDAHULUAN 1.1 LATAR BELAKANG"), TK_PENDAHULUAN),
    chapter(2, "DASAR TEORI", ref(18, "BAB 2 DASAR TEORI")),
    chapter(3, "METODE PENELITIAN", ref(18, "BAB 3 METODE PENELITIAN")),
    chapter(4, "HASIL DAN PEMBAHASAN", ref(18, "BAB 4 HASIL DAN PEMBAHASAN")),
    chapter(5, "PENUTUP", ref(18, "BAB 5 PENUTUP"), ["Kesimpulan", "Saran"]),
    bibliography("DAFTAR PUSTAKA", ref(37, "Format penulisan daftar pustaka mengacu pada format jurnal IEEE")),
    appendix("LAMPIRAN", ref(40, "Halaman lampiran diposisikan setelah halaman daftar pustaka")),
    text("biodata", "RIWAYAT HIDUP", "unnumbered_chapter", ref(18, "DAFTAR PUSTAKA LAMPIRAN RIWAYAT HIDUP"), required=False),
]

TK_PROPOSAL = [
    title_page("PROPOSAL TUGAS AKHIR", "Program Studi\n{study_program}", "Diajukan Oleh", TK_LINES,
               ref(23, "Format halaman judul proposal dan laporan tugas akhir adalah identik"),
               requires=("title", "author", "student_id", "study_program", "month", "year")),
    approval("PENGESAHAN PROPOSAL TUGAS AKHIR", "Halaman Pengesahan", "",
             ["Nama/NIM|{author}/{student_id}", "Bidang|"],
             "Proposal tugas akhir ini telah disetujui oleh Dosen Pembimbing.\nBanda Aceh, {approved_date}",
             ["Pembimbing I,|{supervisors.0.name}|NIP. {supervisors.0.nip}",
              "Pembimbing II,|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
             "", [], [], ref(27, "Format halaman pengesahan proposal ditunjukkan pada Gambar 4.5"),
             ["title", "author", "student_id", "supervisors.0.name"]),
    abstract("abstract_id", "ABSTRAK", "ABSTRAK", ref(14, "Abstrak memuat penjelasan ringkas dari kegiatan penelitian"),
             "keywords_id", "Kata kunci:"),
    {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "DAFTAR ISI",
     "source_ref": ref(14, "Bagian ini berisi daftar sub-judul, judul bab, dan sub-bab")},
    chapter(1, "PENDAHULUAN", ref(13, "BAB I. PENDAHULUAN 1.1 LATAR BELAKANG"),
            ["Latar Belakang", "Rumusan Masalah", "Ruang Lingkup", "Tujuan Penelitian", "Urgensi/Manfaat Penelitian",
             "Sistematika Penulisan"]),
    chapter(2, "DASAR TEORI", ref(13, "BAB II. DASAR TEORI")),
    chapter(3, "METODE DAN JADWAL PENELITIAN", ref(13, "BAB III. METODE DAN JADWAL PENELITIAN"),
            ["Metode Penelitian", "Jadwal Penelitian"]),
    chapter(4, "KELUARAN YANG DIHARAPKAN", ref(13, "BAB IV KELUARAN YANG DIHARAPKAN")),
    bibliography("DAFTAR PUSTAKA", ref(17, "Daftar pustaka berisi bahan bacaan (literature) yang diacu langsung")),
    appendix("LAMPIRAN", ref(13, "BAB IV KELUARAN YANG DIHARAPKAN DAFTAR PUSTAKA LAMPIRAN")),
]

# --- D3 Teknik Listrik ---------------------------------------------------------------------------------------------
D3_LINES = ["PROGRAM STUDI DIPLOMA III", "JURUSAN TEKNIK ELEKTRO - FAKULTAS TEKNIK", "UNIVERSITAS SYIAH KUALA", "{year}"]
D3_LAPORAN = [
    title_page("TUGAS AKHIR", "Diajukan untuk melengkapi sebagian persyaratan akademik guna\nmemperoleh gelar Diploma-III {degree}",
               "Oleh:", D3_LINES, ref(15, "Format dan contoh halaman judul tugas akhir dapat dilihat pada Gambar 3.1")),
    approval("LEMBAR PENGESAHAN", "Halaman Pengesahan", "", ["Nama|{author}", "NPM|{student_id}", "Bidang|"],
             "Telah disidangkan dihadapan Tim Penguji Ujian Tugas Akhir\nProgram Studi D3 Teknik Listrik, Jurusan Teknik "
             "Elektro dan Komputer,\nFakultas Teknik, Universitas Syiah Kuala, pada {passed_date},\ndan dinyatakan LULUS.\n"
             "Tim Penguji",
             ["Ketua Sidang/Penguji,||", "Anggota/Penguji,||"], "", ["Anggota/Penguji,||", "Pembimbing I,|{supervisors.0.name}|"],
             ["Banda Aceh, {approved_date}", "Mengesahkan,", "Koordinator Program Studi D3 Teknik Listrik,", NBSP, NBSP,
              "{program_coordinator.name}", "NIP. {program_coordinator.nip}"],
             ref(17, "Format halaman pengesahan skripsi ditunjukkan pada Gambar 3.3"),
             ["title", "author", "student_id", "supervisors.0.name", "program_coordinator.name"]),
    text("foreword", "KATA PENGANTAR", "unnumbered_chapter", ref(18, "Isi kata pengantar pada contoh Gambar 4.7")),
    abstract("abstract_id", "ABSTRAK", "ABSTRAK", ref(14, "Format pokok bahasan yang dibahas secara lebih rinci"),
             "keywords_id", "Kata kunci:", required=False),
    *lists(["DAFTAR ISI", "DAFTAR GAMBAR", "DAFTAR TABEL", "DAFTAR LAMPIRAN"],
           [ref(19, "Penulisan daftar isi harus menggunakan Table of Content (TOC)"),
            ref(21, "Gambar 3.6 Format penulisan daftar gambar"), ref(21, "Gambar 3.7 Format penulisan daftar tabel"),
            ref(26, "Halaman lampiran diposisikan setelah halaman daftar pustaka")]),
    text("abbreviations", "DAFTAR SINGKATAN", "unnumbered_chapter",
         ref(21, "Singkatan yang mengandung arti penting dalam penelitian dicantumkan"), required=False),
    chapter(1, "PENDAHULUAN", ref(11, "BAB 1 PENDAHULUAN 1.1 LATAR BELAKANG"), TK_PENDAHULUAN),
    chapter(2, "DASAR TEORI", ref(11, "BAB 2 DASAR TEORI")),
    chapter(3, "METODE PENELITIAN", ref(11, "BAB 3 METODE PENELITIAN")),
    chapter(4, "HASIL DAN PEMBAHASAN", ref(11, "BAB 4 HASIL DAN PEMBAHASAN")),
    chapter(5, "PENUTUP", ref(11, "BAB 5 PENUTUP"), ["Kesimpulan", "Saran"]),
    bibliography("DAFTAR PUSTAKA", ref(25, "Format penulisan daftar pustaka mengacu pada format Harvard Style")),
    appendix("LAMPIRAN", ref(26, "Halaman lampiran diposisikan setelah halaman daftar pustaka")),
    text("biodata", "DAFTAR RIWAYAT HIDUP", "unnumbered_chapter", ref(14, "Lampiran • Daftar Riwayat Hidup"), required=False),
]

# --- Teknik Mesin --------------------------------------------------------------------------------------------------
TM_LINES = ["PROGRAM STUDI TEKNIK MESIN", "JURUSAN TEKNIK MESIN DAN INDUSTRI", "FAKULTAS TEKNIK UNIVERSITAS SYIAH KUALA",
            "DARUSSALAM, BANDA ACEH", "{year}"]
TM_IDENT = ["Nama|{author}", "NIM|{student_id}", "Program Studi|{study_program}", "Bidang|"]

TM_TA = [
    title_page("TUGAS AKHIR", "diajukan untuk memenuhi sebagian dari syarat-syarat\nyang diperlukan untuk memperoleh\n"
               "Ijazah {degree}", "Disusun oleh:", TM_LINES, ref(46, "Lampiran 2 Contoh Lembaran Judul"), logo_width="4cm"),
    approval("LEMBARAN PENGESAHAN", "LEMBARAN PENGESAHAN", "", TM_IDENT,
             "Telah disidangkan pada tingkat jurusan pada tanggal\n{passed_date} dan dinyatakan lulus, sehingga memenuhi\n"
             "sebagian syarat-syarat yang diperlukan untuk memperoleh ijazah\nsarjana teknik pada Program Studi Teknik Mesin,\n"
             "Fakultas Teknik, Universitas Syiah Kuala.\nDarussalam, {approved_date}\nDisetujui/disahkan:",
             ["Pembimbing|{supervisors.0.name}|NIP. {supervisors.0.nip}",
              "Co. Pembimbing|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
             "", [], ["Mengetahui/Menyetujui,", "Koordinator Program Studi Teknik Mesin", NBSP, NBSP,
                      "{program_coordinator.name}", "NIP. {program_coordinator.nip}"],
             ref(48, "Lampiran 4 Contoh Lembaran Pengesahan"),
             ["title", "author", "student_id", "study_program", "supervisors.0.name", "program_coordinator.name"]),
    text("foreword", "KATA PENGANTAR", "unnumbered_chapter", ref(49, "Lampiran 5 Contoh Lembaran Kata Pengantar")),
    text("abstract_id", "ABSTRAK", "abstract", ref(28, "Bagian ringkasan/abstrak yang ditempatkan di awal penulisan"),
         toc_title="ABSTRAK"),
    *lists(["DAFTAR ISI", "DAFTAR GAMBAR", "DAFTAR TABEL", "DAFTAR LAMPIRAN"],
           [ref(34, "Lembaran daftar isi (halaman vi dan seterusnya)"), ref(34, "Lembaran daftar gambar"),
            ref(34, "Lembaran daftar tabel"), ref(34, "Lembaran daftar lampiran")]),
    chapter(1, "PENDAHULUAN", ref(28, "Pendahuluan ditulis tanpa heading ( pasal )")),
    chapter(2, "TINJAUAN KEPUSTAKAAN", ref(29, "Tinjauan kepustakaan bertujuan memberikan landasan teori")),
    chapter(3, "METODE PENELITIAN", ref(32, "Metode penulisan untuk kelima bentuk penelitian adalah sama kecuali pada BAB III"),
            locked=False),
    chapter(4, "HASIL DAN PEMBAHASAN", ref(30, "Tinjauan bab ini adalah mengungkapkan hasil penelitian")),
    chapter(5, "KESIMPULAN DAN SARAN", ref(31, "Kesimpulan ditarik penulis dari pengujian /penelitian")),
    bibliography("DAFTAR KEPUSTAKAAN", ref(39, "Daftar kepustakaan adalah daftar sumber bacaan")),
    appendix("LAMPIRAN", ref(43, "Bagian lampiran atau appendix terdiri dari")),
]

TM_PROPOSAL = [
    title_page("PROPOSAL TUGAS AKHIR", "", "Disusun Oleh", TM_LINES, ref(10, "PROPOSAL TUGAS AKHIR"), logo_width="4cm",
               requires=("title", "author", "student_id", "year")),
    approval("LEMBARAN PENGESAHAN", "LEMBARAN PENGESAHAN", "",
             [*TM_IDENT[:3], "Jurusan|Teknik Mesin dan Industri", "Bidang|"],
             "Proposal ini disetujui untuk mengikuti Seminar Proposal Tugas Akhir.\nDarussalam, {approved_date}",
             ["Dosen Pembimbing|{supervisors.0.name}|NIP. {supervisors.0.nip}",
              "Co. Pembimbing|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
             "", [], ["Koordinator Tugas Akhir,", NBSP, NBSP, DOTS, "NIP."],
             ref(11, "Proposal ini disetujui untuk mengikuti Seminar Proposal Tugas Akhir"),
             ["title", "author", "student_id", "study_program", "supervisors.0.name"]),
    {"key": "toc", "kind": "generated", "source": "toc", "required": False, "toc_title": "DAFTAR ISI",
     "source_ref": ref(6, "Proposal tugas akhir yang diajukan harus disusun secara komprehensif")},
    chapter(1, "PENDAHULUAN", ref(7, "Ruang Lingkup berisi daftar Mata Kuliah Keahlian dan Kata Kunci"),
            ["Ruang Lingkup", "Latar Belakang", "Perumusan Masalah", "Tujuan dan Manfaat"]),
    chapter(2, "TINJAUAN PUSTAKA DAN DASAR TEORI", ref(8, "Menggunakan literatur terbaru, relevan, dan valid")),
    chapter(3, "METODOLOGI", ref(8, "Uraikan metode yang digunakan dalam penelitian secara rinci"), ["Metodologi", "Jadwal Kegiatan"]),
    bibliography("DAFTAR PUSTAKA", ref(8, "Daftar pustaka mengacu kepada sistem referensi publikasi ilmiah")),
    appendix("LAMPIRAN", ref(6, "tidak termasuk halaman judul, pengesahan dan lampiran")),
]

# =================================================================================================================
# Template umum Fakultas Teknik (FT-USK): untuk prodi FT yang belum punya panduan sendiri
# =================================================================================================================
# Aturan yang paling umum di keempat panduan prodi = pedoman Teknik Komputer (teksnya dipakai ulang pedoman D3
# Teknik Listrik 2022; margin dan spasinya sama dengan Teknik Industri). Teks khusus TK diganti data dokumen.

FT_NOTES = {**TK_NOTES, "prefix": "FT"}
FT_RULES = tk_rules(FT_NOTES, citation=("ieee", 37, "Format penulisan daftar pustaka mengacu pada format jurnal IEEE",
                                        "ISU FT-I7: Teknik Industri memakai APA, Teknik Mesin nomor urut, D3 Teknik Listrik Harvard"))

FT_ISSUES = [
    {"code": "FT-I1", "pages": [1, 3], "location": "sampul & Kata Pengantar (PDF 1 & 3)",
     "description": "Template fakultas memakai Buku Pedoman Penulisan Tugas Akhir Prodi Teknik Komputer versi 1.0 "
                    "(Copyright 2018) sebagai dasar; belum ada panduan tugas akhir tingkat Fakultas Teknik. Pedoman D3 "
                    "Teknik Listrik 2022 adalah revisi dari teks yang sama, jadi aturannya masih dipakai",
     "proposed_resolution": "Pakai sementara sampai fakultas mengonfirmasi; bila terbit panduan tingkat fakultas, buat "
                            "pedoman baru"},
    {"code": "FT-I2", "pages": [22, 35], "location": "Bab 4 Format Penulisan (PDF 22-41)",
     "description": "Penomoran halaman (gaya, posisi, jarak) tidak diatur dalam teks pedoman",
     "proposed_resolution": "Usulan: Romawi kecil di bagian awal, angka Arab di isi, keduanya di tengah bawah 1,5 cm dari tepi "
                            "(Gambar 4.14 memperlihatkan nomor di bawah); cocokkan dengan template Word prodi"},
    {"code": "FT-I3", "pages": [22, 30, 31, 34, 36, 40], "location": "Bab 4 Format Penulisan (PDF 22-41)",
     "description": "Tidak diatur tegas: besar indentasi alinea, spasi abstrak/daftar isi/daftar pustaka/kutipan, "
                    "jarak teks dengan gambar/tabel, format keterangan (tebal, spasi), catatan tabel, judul lebih dari "
                    "satu baris, daftar lampiran, indentasi gantung daftar pustaka",
     "proposed_resolution": "Pakai usulan di catatan setiap aturan (diukur dari contoh gambar), lalu sesuaikan dengan "
                            "template Word resmi prodi"},
    {"code": "FT-I4", "pages": [34, 35], "location": "4.10 Halaman Bab & Gambar 4.14 (PDF 34-35)",
     "description": "Subbab tingkat 1 \"Titlecase\" menurut teks aturan tetapi kapital semua pada contoh (1.1 LATAR "
                    "BELAKANG) dan daftar isi; subbab tingkat 2 tidak tebal, padahal layout pack mencetak semua subjudul tebal",
     "proposed_resolution": "Ikuti teks aturan (Huruf Awal Kapital, tebal); subjudul tidak tebal ditambahkan di versi layout "
                            "pack berikutnya"},
    {"code": "FT-I5", "pages": [13, 18], "location": "Bab 2-3 (PDF 13 & 18)",
     "description": "Struktur proposal menulis \"BAB I.\" (Romawi) dan menyebut pernyataan keaslian, sedangkan skripsi dan "
                    "format penulisan memakai \"BAB 1\"; daftar bagian proposal tidak memuat pernyataan keaslian",
     "proposed_resolution": "Proposal memakai BAB 1 seperti skripsi (satu pedoman satu aturan) dan tanpa pernyataan keaslian"},
    {"code": "FT-I6", "pages": [24, 28, 40], "location": "Gambar 4.2, 4.6 & 4.12 (PDF 24-41)",
     "description": "Belum dapat dibentuk sistem: bulan dan tahun sampul miring; logo di antara NIM dan jurusan (sudah "
                    "sesuai); kalimat pembuka pengesahan sebelum identitas; tabel Tim Penguji (huruf Calibri) dan nama "
                    "penguji belum ada di data dokumen; nomor halaman lampiran A-1, B-1; sampul hardcover hijau tua "
                    "bertinta emas; nama jurusan pada sampul dan pengesahan (data jurusan belum ada: sampul memuat prodi "
                    "dan fakultas, pengesahan oleh Koordinator Program Studi)",
     "proposed_resolution": "Tanda tangan Tim Penguji disusun berpasangan, nama penguji dilengkapi saat cetak; lainnya "
                            "ditampilkan sebagai panduan"},
    {"code": "FT-I7", "pages": [22, 34, 37], "location": "seluruh pedoman (perbandingan dengan pedoman prodi lain)",
     "description": "Template umum ini dipakai prodi FT tanpa panduan sendiri; tiga panduan prodi lain berbeda darinya: Teknik Industri v2.0 "
                    "(2020) memakai rujukan APA, judul bab \"BAB 2 / Landasan Teori\" 16 pt Huruf Awal Kapital, subjudul "
                    "14 pt, alinea menjorok 1 cm, abstrak minimal 5 kata kunci; Teknik Mesin (2020) memakai margin atas 4 cm "
                    "(5 cm di halaman bab), nomor halaman isi kanan atas, \"BAB I\" Romawi, alinea 7 ketukan, rujukan nomor "
                    "urut, abstrak maksimal 300 kata, lampiran per kelompok A/B/C; D3 Teknik Listrik v2 (2022) tanpa abstrak "
                    "dan pernyataan keaslian, rujukan Harvard",
     "proposed_resolution": "Satu template umum (D3/S1) dengan pilihan format di data dokumen: \"Format prodi\" (Umum/Teknik "
                            "Komputer, Teknik Industri, Teknik Mesin, D3 Teknik Listrik; aturan dan susunan bagian diambil "
                            "dari pedoman prodinya) dan \"Gaya rujukan\" (APA, IEEE, Harvard). Prodi tanpa panduan memakai "
                            "format umum"},
]

# Pedoman TK menulis "JURUSAN TEKNIK ELEKTRO DAN KOMPUTER"; data jurusan belum ada (ISU FT-I6), jadi baris itu dilewati
FT_LINES = ["FAKULTAS TEKNIK UNIVERSITAS SYIAH KUALA", "DARUSSALAM, BANDA ACEH", "{month} {year}"]
FT_APPROVAL = approval(
    "PENGESAHAN SKRIPSI", "Halaman Pengesahan", "", ["Nama/NIM|{author}/{student_id}", "Bidang|"],
    "Telah disidangkan dihadapan Tim Penguji Ujian Skripsi\nProgram Studi {study_program}, Fakultas Teknik,\n"
    "Universitas Syiah Kuala, pada {passed_date},\ndan dinyatakan LULUS.\nTim Penguji:",
    ["Ketua Sidang/Penguji,||", "Anggota/Penguji,||"], "",
    ["Pembimbing I,|{supervisors.0.name}|", "Pembimbing II,|{supervisors.1.name}|"],
    # Pedoman TK: disahkan Ketua Jurusan; data jurusan belum ada (ISU FT-I6), jadi disahkan Koordinator Program Studi
    ["Banda Aceh, {approved_date}", "Mengesahkan,", "Koordinator Program Studi {study_program},", NBSP, NBSP,
     "{program_coordinator.name}", "NIP. {program_coordinator.nip}"],
    ref(28, "Format halaman pengesahan skripsi ditunjukkan pada Gambar 4.6"),
    ["title", "author", "student_id", "study_program", "supervisors.0.name", "program_coordinator.name"])

FT_SKRIPSI = [
    title_page("SKRIPSI", "Program Studi\n{study_program}", "Diajukan Oleh", FT_LINES,
               ref(24, "Format dan contoh halaman judul tugas akhir dapat dilihat pada Gambar"),
               requires=("title", "author", "student_id", "study_program", "month", "year")),
    statement("PERNYATAAN KEASLIAN SKRIPSI", "PERNYATAAN KEASLIAN SKRIPSI", "", [],
              ["Saya menyatakan dengan sesungguhnya tugas akhir dengan judul \u201c{title}\u201d bukan merupakan tiruan atau "
               "duplikasi dari tugas akhir atau karya ilmiah yang telah dipublikasi pihak lain, kecuali bagian yang sumber "
               "informasinya dicantumkan sebagaimana mestinya. Bila ditemukan hal-hal yang tidak sesuai dengan isi "
               "pernyataan ini, saya menerima dan menghormati segala konsekuensi akademis yang diberikan Program Studi "
               "{study_program} dan Fakultas Teknik, Universitas Syiah Kuala."],
              ref(26, "Lembar pernyataan keaslian tugas akhir (skripsi) berikut dengan format")),
    FT_APPROVAL,
    text("foreword", "KATA PENGANTAR", "unnumbered_chapter", ref(29, "Isi kata pengantar pada contoh Gambar 4.7")),
    text("dedication", "PERSEMBAHAN", "unnumbered_chapter", ref(20, "Lembar ini adalah halaman opsional"), required=False),
    abstract("abstract_id", "ABSTRAK", "ABSTRAK", ref(19, "Abstrak ditulis dalam bahasa Indonesia dan bahasa Inggris"),
             "keywords_id", "Kata kunci:"),
    abstract("abstract_en", "ABSTRACT", "ABSTRACT", ref(19, "Abstrak ditulis dalam bahasa Indonesia dan bahasa Inggris"),
             "keywords_en", "Keywords:"),
    *lists(["DAFTAR ISI", "DAFTAR GAMBAR", "DAFTAR TABEL", "DAFTAR LAMPIRAN"], TK_LIST_SRC),
    text("abbreviations", "DAFTAR SINGKATAN", "unnumbered_chapter",
         ref(33, "Singkatan yang mengandung arti penting dalam penelitian dicantumkan"), required=False),
    chapter(1, "PENDAHULUAN", ref(18, "BAB 1 PENDAHULUAN 1.1 LATAR BELAKANG"), TK_PENDAHULUAN),
    chapter(2, "DASAR TEORI", ref(18, "BAB 2 DASAR TEORI")),
    chapter(3, "METODE PENELITIAN", ref(18, "BAB 3 METODE PENELITIAN")),
    chapter(4, "HASIL DAN PEMBAHASAN", ref(18, "BAB 4 HASIL DAN PEMBAHASAN")),
    chapter(5, "PENUTUP", ref(18, "BAB 5 PENUTUP"), ["Kesimpulan", "Saran"]),
    bibliography("DAFTAR PUSTAKA", ref(37, "Format penulisan daftar pustaka mengacu pada format jurnal IEEE")),
    appendix("LAMPIRAN", ref(40, "Halaman lampiran diposisikan setelah halaman daftar pustaka")),
    text("biodata", "RIWAYAT HIDUP", "unnumbered_chapter", ref(18, "DAFTAR PUSTAKA LAMPIRAN RIWAYAT HIDUP"), required=False),
]

FT_PROPOSAL = [
    title_page("PROPOSAL TUGAS AKHIR", "Program Studi\n{study_program}", "Diajukan Oleh", FT_LINES,
               ref(23, "Format halaman judul proposal dan laporan tugas akhir adalah identik"),
               requires=("title", "author", "student_id", "study_program", "month", "year")),
    approval("PENGESAHAN PROPOSAL TUGAS AKHIR", "Halaman Pengesahan", "",
             ["Nama/NIM|{author}/{student_id}", "Bidang|"],
             "Proposal tugas akhir ini telah disetujui oleh Dosen Pembimbing.\nBanda Aceh, {approved_date}",
             ["Pembimbing I,|{supervisors.0.name}|NIP. {supervisors.0.nip}",
              "Pembimbing II,|{supervisors.1.name}|NIP. {supervisors.1.nip}"],
             "", [], [], ref(27, "Format halaman pengesahan proposal ditunjukkan pada Gambar 4.5"),
             ["title", "author", "student_id", "supervisors.0.name"]),
    abstract("abstract_id", "ABSTRAK", "ABSTRAK", ref(14, "Abstrak memuat penjelasan ringkas dari kegiatan penelitian"),
             "keywords_id", "Kata kunci:"),
    {"key": "toc", "kind": "generated", "source": "toc", "required": True, "toc_title": "DAFTAR ISI",
     "source_ref": ref(14, "Bagian ini berisi daftar sub-judul, judul bab, dan sub-bab")},
    chapter(1, "PENDAHULUAN", ref(13, "BAB I. PENDAHULUAN 1.1 LATAR BELAKANG"),
            ["Latar Belakang", "Rumusan Masalah", "Ruang Lingkup", "Tujuan Penelitian", "Urgensi/Manfaat Penelitian",
             "Sistematika Penulisan"]),
    chapter(2, "DASAR TEORI", ref(13, "BAB II. DASAR TEORI")),
    chapter(3, "METODE DAN JADWAL PENELITIAN", ref(13, "BAB III. METODE DAN JADWAL PENELITIAN"),
            ["Metode Penelitian", "Jadwal Penelitian"]),
    chapter(4, "KELUARAN YANG DIHARAPKAN", ref(13, "BAB IV KELUARAN YANG DIHARAPKAN")),
    bibliography("DAFTAR PUSTAKA", ref(17, "Daftar pustaka berisi bahan bacaan (literature) yang diacu langsung")),
    appendix("LAMPIRAN", ref(13, "BAB IV KELUARAN YANG DIHARAPKAN DAFTAR PUSTAKA LAMPIRAN")),
]

# =================================================================================================================


# Aturan layout pack 0.3.0: diberi kode SETELAH aturan lama agar kode aturan yang sudah disetujui tidak bergeser.
LAYOUT_030 = ["heading.section.number_format", "heading.subsection.font_size", "page.chapter_margin_top",
              "pagination.chapter_page_position", "caption.font_size", "spacing.bibliography_entry_gap"]


def _ordered(table: dict) -> list:
    return sorted(k for k in table if k not in LAYOUT_030) + [k for k in LAYOUT_030 if k in table]


def rules(guideline: str, table: dict) -> dict:
    out = {}
    for i, key in enumerate(_ordered(table), start=1):
        value, page, quote, note = table[key]
        out[key] = {"value": value, "status": "extracted",
                    "source": {"guideline_rule_id": f"{guideline}-R{i:03d}", "page": page, "quote": quote,
                               "inherited_from": None, "note": note}}
    return out


GUIDELINES = {
    "umum": {"code": "FT-USK", "prodi": None, "short": "FT", "issued": "2018-01-01", "page_count": 56,
             "title": "Fakultas Teknik - Universitas Syiah Kuala",
             "issuer": "Program Studi Teknik Komputer, Jurusan Teknik Elektro dan Komputer, Fakultas Teknik Universitas "
                       "Syiah Kuala",
             "notes": "Template umum Fakultas Teknik untuk prodi yang belum punya panduan sendiri. Dasar: Buku Pedoman "
                      "Penulisan Tugas Akhir versi 1.0, Program Studi Teknik Komputer (Copyright 2018; tanggal tidak "
                      "tercantum, issued_on memakai 1 Januari 2018). Panduan prodi lain dibandingkan di isu FT-I7. "
                      "Halaman PDF = halaman tercetak + 6.",
             "offset": 6, "rules": FT_RULES, "issues": FT_ISSUES,
             "templates": [("tugas-akhir.json", "FT-USK-2018-TA", "Tugas Akhir", "undergraduate_thesis", None, FT_SKRIPSI),
                           ("proposal-tugas-akhir.json", "FT-USK-2018-PROPOSAL", "Tugas Akhir",
                            "undergraduate_thesis_proposal", None, FT_PROPOSAL)]},
    "ti": {"code": "FT-USK-TI", "prodi": "Teknik Industri", "short": "TI", "issued": "2020-04-27", "page_count": 70,
           "title": "Panduan Tugas Akhir Prodi Teknik Industri v2.0 - Fakultas Teknik - Universitas Syiah Kuala",
           "issuer": "Koordinator Program Studi Teknik Industri, Fakultas Teknik Universitas Syiah Kuala",
           "notes": "Panduan Tugas Akhir Program Studi Teknik Industri v2.0 (Darussalam, 27 April 2020). Halaman PDF = halaman "
                    "tercetak + 6.", "offset": 6, "rules": TI_RULES, "issues": TI_ISSUES,
           "templates": [("skripsi-teknik-industri.json", "FT-USK-2020-SKRIPSI-TI", "Tugas Akhir", "undergraduate_thesis",
                          None, TI_SKRIPSI),
                         ("proposal-teknik-industri.json", "FT-USK-2020-PROPOSAL-TI", "Tugas Akhir",
                          "undergraduate_thesis_proposal", None, TI_PROPOSAL)]},
    "tk": {"code": "FT-USK-TK", "prodi": "Teknik Komputer", "short": "TK", "issued": "2018-01-01", "page_count": 56,
           "title": "Buku Pedoman Penulisan Tugas Akhir Prodi Teknik Komputer v1.0 - Fakultas Teknik - Universitas Syiah Kuala",
           "issuer": "Program Studi Teknik Komputer, Jurusan Teknik Elektro dan Komputer, Fakultas Teknik Universitas Syiah Kuala",
           "notes": "Buku Pedoman Penulisan Tugas Akhir versi 1.0, Program Studi Teknik Komputer (Copyright 2018; tanggal "
                    "tidak tercantum, issued_on memakai 1 Januari 2018). Halaman PDF = halaman tercetak + 6.",
           "offset": 6, "rules": TK_RULES, "issues": TK_ISSUES,
           "templates": [("skripsi-teknik-komputer.json", "FT-USK-2018-SKRIPSI-TK", "Tugas Akhir", "undergraduate_thesis",
                          None, TK_SKRIPSI),
                         ("proposal-teknik-komputer.json", "FT-USK-2018-PROPOSAL-TK", "Tugas Akhir",
                          "undergraduate_thesis_proposal", None, TK_PROPOSAL)]},
    "tm": {"code": "FT-USK-TM", "prodi": "Teknik Mesin", "short": "TM", "issued": "2020-09-01", "page_count": 51,
           "title": "Buku Panduan Penulisan Proposal Tugas Akhir dan Tugas Akhir Prodi Teknik Mesin - Fakultas Teknik - "
                    "Universitas Syiah Kuala",
           "issuer": "Koordinator Program Studi Teknik Mesin, Fakultas Teknik Universitas Syiah Kuala",
           "notes": "Buku Panduan Penulisan Proposal Tugas Akhir dan Tugas Akhir, Program Studi Teknik Mesin (Banda Aceh, "
                    "September 2020). Halaman PDF = halaman tercetak + 4.", "offset": 4, "rules": TM_RULES,
           "issues": TM_ISSUES,
           "templates": [("tugas-akhir-teknik-mesin.json", "FT-USK-2020-TGA-TM", "Tugas Akhir", "undergraduate_thesis",
                          None, TM_TA),
                         ("proposal-teknik-mesin.json", "FT-USK-2020-PROPOSAL-TM", "Tugas Akhir",
                          "undergraduate_thesis_proposal", None, TM_PROPOSAL)]},
    "d3tl": {"code": "FT-USK-D3TL", "prodi": "Teknik Listrik", "label": "D3 Teknik Listrik", "short": "D3TL", "issued": "2022-02-01", "page_count": 32,
             "title": "Panduan Penulisan Laporan Tugas Akhir D3 Teknik Listrik v2 - Fakultas Teknik - Universitas Syiah Kuala",
             "issuer": "Koordinator Program Studi D3 Teknik Listrik, Fakultas Teknik Universitas Syiah Kuala",
             "notes": "Panduan Penulisan Laporan Tugas Akhir Diploma III Teknik Listrik v2 (Banda Aceh, 1 Februari 2022). "
                      "Halaman PDF = halaman tercetak + 5.", "offset": 5, "rules": D3_RULES, "issues": D3_ISSUES,
             "templates": [("laporan-ta-d3-teknik-listrik.json", "FT-USK-2022-LAPORAN-D3TL", "Tugas Akhir",
                            "undergraduate_thesis", "laporan_ta_d3", D3_LAPORAN)]},
}


# Template umum memuat pilihan format "Format prodi": aturan dan susunan bagian setiap prodi yang punya panduan diambil
# dari pedoman prodinya (aturan tetap bersumber dan baru dapat terbit setelah disetujui). Teknik Komputer = format umum.
FORMAT_PRODI = {  # file template umum -> [(gkey, value, label, file template prodi)]
    "tugas-akhir.json": [("ti", "teknik_industri", "Teknik Industri", "skripsi-teknik-industri.json"),
                         ("tm", "teknik_mesin", "Teknik Mesin", "tugas-akhir-teknik-mesin.json"),
                         ("d3tl", "d3_teknik_listrik", "D3 Teknik Listrik", "laporan-ta-d3-teknik-listrik.json")],
    "proposal-tugas-akhir.json": [("ti", "teknik_industri", "Teknik Industri", "proposal-teknik-industri.json"),
                                  ("tm", "teknik_mesin", "Teknik Mesin", "proposal-teknik-mesin.json")],
}
# Gaya rujukan: setiap gaya merujuk aturan pedoman prodi yang memakainya.
CITATION_CHOICES = [("apa", "APA", "ti", ("citation.style", "citation.language", "citation.parenthetical_conjunction"),
                     "Seperti panduan Teknik Industri"),
                    ("ieee", "IEEE (nomor urut)", "umum", ("citation.style",), "Seperti panduan Teknik Komputer"),
                    ("harvard", "Harvard (nama, tahun)", "d3tl", ("citation.style",),
                     "Seperti panduan D3 Teknik Listrik")]
FT_VERSION = "0.2.0"   # 0.2.0: template prodi digabung sebagai pilihan format dokumen


def _format_options(fname: str, general: dict, prodi: dict[str, dict]) -> list[dict]:
    g_rules = general["rules"]
    choices = [{"value": "umum", "label": "Umum / Teknik Komputer",
                "help": "Format pedoman Teknik Komputer v1.0; dipakai prodi yang belum punya panduan sendiri"}]
    for gkey, value, label, pfile in FORMAT_PRODI[fname]:
        snap = prodi[pfile]
        p_rules = snap["rules"]
        changed = {}
        for key in sorted(set(g_rules) | set(p_rules)):
            gv = g_rules.get(key, {}).get("value")
            pv = p_rules.get(key, {}).get("value")
            if gv != pv:
                changed[key] = p_rules[key] if key in p_rules else {"value": None, "status": "unknown", "source": None}
        choice = {"value": value, "label": label, "help": f"Format {GUIDELINES[gkey]['title'].split(' - ')[0]}",
                  "rules": changed}
        if snap["structure"] != general["structure"]:
            choice["structure"] = snap["structure"]
        choices.append(choice)
    cite = [{"value": "ikuti_format", "label": "Ikuti format prodi"}]
    for value, label, gkey, keys, help_ in CITATION_CHOICES:
        src = rules(GUIDELINES[gkey]["code"], GUIDELINES[gkey]["rules"])
        cite.append({"value": value, "label": label, "help": help_, "rules": {k: src[k] for k in keys}})
    return [{"key": "format_prodi", "label": "Format prodi", "default": "umum",
             "help": "Pilih format panduan tugas akhir prodi Anda. Prodi yang belum punya panduan memakai format umum.",
             "choices": choices},
            {"key": "gaya_rujukan", "label": "Gaya rujukan", "default": "ikuti_format",
             "help": "Ganti hanya bila pembimbing atau prodi meminta gaya rujukan lain.", "choices": cite}]


def build(gkey: str) -> tuple[dict, dict]:
    g = GUIDELINES[gkey]
    rule_set = rules(g["code"], g["rules"])
    outputs = {}
    # Nama: "Template Tugas Akhir - <Prodi> - Fakultas Teknik - Universitas Syiah Kuala"; template umum tanpa prodi.
    prodi_label = g.get("label", g["prodi"])
    for fname, code, kind, doc_type, variant, structure in g["templates"]:
        name = " - ".join(x for x in (f"Template {kind}", prodi_label, FACULTY, UNIV) if x)
        outputs[fname] = {
            "schema_version": "1.0.0",
            "template": {
                "code": code, "name": name, "university": UNIV, "faculty": FACULTY,
                "study_program": g["prodi"], "document_type": doc_type, "variant": variant,
                "version": FT_VERSION if gkey == "umum" else "0.1.0",
                "status": "draft", "is_dummy": False, "layout_pack": {"name": "basic", "version": "0.3.0"},
                "guideline": {"id": g["code"], "title": g["title"], "issued": g["issued"],
                              "scope": "study_program" if g["prodi"] else "faculty"},
            },
            "rules": rule_set,
            "structure": structure,
        }
    seed = {
        "_note": "Dibangun oleh poc/scripts/build_ft_template.py. Aturan diambil dari template di template-library agar provenance tunggal.",
        "university_code": "USK",
        "faculty_code": "FT",
        "guideline": {
            "code": g["code"], "title": g["title"], "issuer": g["issuer"], "document_number": None,
            "issued_on": g["issued"], "effective_from": g["issued"], "page_count": g["page_count"],
            "printed_page_offset": g["offset"], "status": "active", "notes": g["notes"],
        },
        # Pedoman prodi tidak punya template sendiri lagi: aturannya dibawa seed dan dipakai pilihan format template umum.
        "template_files": [f"template-library/{LIB.name}/{name}" for name in outputs] if gkey == "umum" else [],
        **({} if gkey == "umum" else {"rules": rule_set}),
        "extraction_method": "ai_assisted",
        "issues_decision": "Usulan sementara, belum diputuskan pemilik pedoman "
                           + (f"Prodi {prodi_label}." if g["prodi"] else "Fakultas Teknik."),
        "issues": g["issues"],
    }
    return outputs, seed


SEED_DIRS = {k: ROOT / "apps" / "api" / "seed" / ("ft-usk" if k == "umum" else f"ft-usk-{k}") for k in GUIDELINES}

if __name__ == "__main__":
    LIB.mkdir(parents=True, exist_ok=True)
    built = {gkey: build(gkey) for gkey in GUIDELINES}
    prodi_snaps = {name: snap for gkey, (outs, _) in built.items() if gkey != "umum" for name, snap in outs.items()}
    general, _ = built["umum"]
    for name, snap in general.items():
        snap["options"] = _format_options(name, snap, prodi_snaps)
    for name in prodi_snaps:   # template prodi lama digantikan pilihan format
        (LIB / name).unlink(missing_ok=True)
    for gkey, (outputs, seed) in built.items():
        SEED_DIRS[gkey].mkdir(parents=True, exist_ok=True)
        (SEED_DIRS[gkey] / "guideline.json").write_text(json.dumps(seed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if gkey != "umum":
            print(f"{SEED_DIRS[gkey] / 'guideline.json'} ({len(seed['rules'])} aturan, {len(seed['issues'])} isu)")
            continue
        for name, snap in outputs.items():
            (LIB / name).write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"{LIB / name} ({len(snap['rules'])} aturan, {len(snap['structure'])} bagian, "
                  f"{sum(len(o['choices']) for o in snap['options'])} pilihan format)")
        print(f"{SEED_DIRS[gkey] / 'guideline.json'} ({len(seed['issues'])} isu)")

    # Template Magister (Tesis) di folder yang sama
    add_magister(LIB / "tugas-akhir.json", SEED_DIRS["umum"] / "guideline.json", issue_code="FT-I8", official=False, pages=None)
