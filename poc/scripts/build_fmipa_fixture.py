"""Bangun dokumen contoh DUMMY untuk template FMIPA Laporan TA empiris.

Isi dokumen fiktif (bukan karya mahasiswa nyata); nama pejabat juga fiktif.
Output: ../fixtures/dummy/document-fmipa.json dan references-fmipa.json
"""

import itertools
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "fixtures" / "dummy"
_ids = itertools.count(1)

LOREM = ("Penelitian ini merupakan contoh fiktif yang disusun untuk menguji tata letak template tugas akhir. "
         "Kalimat-kalimat di dalamnya tidak memiliki makna ilmiah dan hanya berfungsi mengisi ruang halaman. "
         "Setiap paragraf diharapkan menunjukkan perataan kiri-kanan, indentasi baris pertama, dan jarak antarbaris "
         "sesuai konfigurasi template yang sedang diuji.")


def nid(prefix):
    return f"{prefix}-{next(_ids)}"


def t(s, *marks):
    n = {"type": "text", "text": s}
    if marks:
        n["marks"] = [{"type": m} for m in marks]
    return n


def p(*inl):
    return {"type": "paragraph", "attrs": {"id": nid("p")}, "content": list(inl) or [t(LOREM)]}


def h(lvl, s, hid=None):
    return {"type": "heading", "attrs": {"id": hid or nid("h"), "level": lvl}, "content": [t(s)]}


def cite(*ids, mode="parenthetical", locator=None):
    return {"type": "citation", "attrs": {"reference_ids": list(ids), "locator": locator, "mode": mode}}


def ref(target):
    return {"type": "cross_ref", "attrs": {"target_id": target}}


def cell(s, header=False, colspan=1):
    return {"type": "table_cell", "attrs": {"header": header, "colspan": colspan, "rowspan": 1},
            "content": [{"type": "paragraph", "attrs": {"id": nid("c")}, "content": [t(s)]}]}


def table(tid, caption, header, rows, note=None):
    content = [{"type": "table_row", "content": [cell(x, True) for x in header]}]
    content += [{"type": "table_row", "content": [cell(x) for x in r]} for r in rows]
    return {"type": "table", "attrs": {"id": tid, "caption": caption, "note": note}, "content": content}


def figure(fid, caption):
    return {"type": "figure", "attrs": {"id": fid, "asset_id": "ASSET-001", "caption": caption, "width_ratio": 0.7}}


def eq(eid, src):
    return {"type": "equation", "attrs": {"id": eid, "latex_math": src, "numbered": True}}


def section(key, blocks, title=None):
    return {"id": f"sec-{key}", "section_key": key, "title": title, "content": {"type": "doc", "content": blocks}}


abstract_id = ("Dokumen ini adalah contoh fiktif laporan tugas akhir yang digunakan untuk menguji template "
               "Fakultas Matematika dan Ilmu Pengetahuan Alam. Pengujian mencakup halaman judul, halaman pengesahan, "
               "abstrak, daftar isi, penomoran bab, tabel, gambar, persamaan, sitasi, daftar kepustakaan, dan lampiran. "
               "Seluruh isi tidak memiliki makna ilmiah. Hasil pengujian menunjukkan bahwa format dapat diatur melalui "
               "konfigurasi tanpa mengubah kode generator.")
abstract_en = ("This document is a fictitious example of an undergraduate thesis used to test the template of the "
               "Faculty of Mathematics and Natural Sciences. The test covers the title page, approval page, abstract, "
               "table of contents, chapter numbering, tables, figures, equations, citations, references, and appendices. "
               "The content has no scientific meaning.")

long_rows = [[str(i), f"Sampel {i:02d}", f"{20 + i * 0.37:.2f}".replace(".", ","), f"{70 + (i * 7) % 20}"] for i in range(1, 41)]

doc = {
    "schema_version": "1.0.0",
    "template_version_id": "FMIPA-USK-2024-TA-EMPIRIS@0.1.0",
    "metadata": {
        "title": "Analisis Data Contoh untuk Pengujian Template Laporan Tugas Akhir FMIPA",
        "title_en": "Analysis of Sample Data for Testing the FMIPA Undergraduate Thesis Template",
        "author": "Mahasiswa Contoh",
        "student_id": "0000000000",
        "birth_place_date": "Banda Aceh, 1 Januari 2004",
        "degree": "Sarjana Sains",
        "study_program": "Contoh (DUMMY)",
        "department": "Contoh (DUMMY)",
        "faculty": "Matematika dan Ilmu Pengetahuan Alam",
        "university": "Universitas Syiah Kuala",
        "city": "Banda Aceh",
        "month": "Desember",
        "year": 2026,
        "supervisors": [{"name": "Dosen Pembimbing Satu (DUMMY)", "nip": "000000000000000001"},
                        {"name": "Dosen Pembimbing Dua (DUMMY)", "nip": "000000000000000002"}],
        "dean": {"name": "Nama Dekan (DUMMY)", "nip": "000000000000000003"},
        "program_coordinator": {"name": "Nama Koordinator Prodi (DUMMY)", "nip": "000000000000000004"},
        "passed_date": "Senin, 14 Desember 2026",
        "approved_date": "Senin, 21 Desember 2026",
        "signed_date": "21 Desember 2026",
        "keywords_id": ["template", "tugas akhir", "LaTeX", "pengujian", "dokumen terstruktur"],
        "keywords_en": ["template", "undergraduate thesis", "LaTeX", "testing", "structured document"],
    },
    "sections": [
        section("abstract_id", [p(t(abstract_id))]),
        section("abstract_en", [p(t(abstract_en))]),
        section("foreword", [
            p(t("Puji syukur dipanjatkan ke hadirat Allah SWT sehingga contoh laporan ini dapat diselesaikan. "
                "Ucapan terima kasih disampaikan kepada pihak-pihak fiktif yang namanya tidak dicantumkan.")),
            p(), p(t("Banda Aceh, Desember 2026")),
        ]),
        section("chapter_1", [
            h(1, "Latar Belakang"), p(t("Penulisan tugas akhir memerlukan format yang konsisten "), cite("ref-pan"), t(". ")), p(), p(),
            h(1, "Rumusan Masalah"), p(),
            h(1, "Tujuan Penelitian"), p(),
            h(1, "Manfaat Penelitian"), p(),
        ]),
        section("chapter_2", [
            h(1, "Landasan Teori", "h-teori"),
            p(t("Menurut "), cite("ref-kim", mode="narrative"), t(", tata letak dokumen memengaruhi keterbacaan. "
              "Hal serupa dilaporkan oleh beberapa peneliti "), cite("ref-kimlee"), t(" dan "), cite("ref-miller"), t(".")),
            h(2, "Model regresi sederhana"),
            p(t("Hubungan antara dua peubah dinyatakan pada "), ref("eq-reg"), t(":")),
            eq("eq-reg", "y = \\beta_0 + \\beta_1 x + \\varepsilon"),
            p(t("dengan y adalah peubah tak bebas dan x adalah peubah bebas. Rata-rata sampel dihitung dengan "), ref("eq-mean"), t(".")),
            eq("eq-mean", "\\bar{x} = \\frac{1}{n} \\sum_{i=1}^{n} x_i"),
            h(2, "Penelitian terdahulu"), p(),
            table("tab-terdahulu", "Ringkasan penelitian terdahulu yang relevan dengan penelitian ini dan menjadi dasar perumusan hipotesis",
                  ["No.", "Peneliti", "Metode", "Temuan"],
                  [["1", "Kim (2002)", "Survei", "Tata letak memengaruhi keterbacaan"],
                   ["2", "Kim dan Lee (2002)", "Eksperimen", "Spasi baris berpengaruh"],
                   ["3", "Miller dkk. (2002)", "Kajian pustaka", "Konsistensi format penting"]],
                  note="Sumber: diolah dari berbagai rujukan fiktif."),
            figure("fig-kerangka", "Kerangka pemikiran penelitian"),
        ]),
        section("chapter_3", [
            h(1, "Tempat dan Waktu Penelitian"), p(),
            h(1, "Alat dan Bahan"),
            table("tab-alat", "Alat dan bahan penelitian", ["Nama", "Spesifikasi", "Jumlah"],
                  [["Komputer", "Prosesor 8 inti", "1 unit"], ["Perangkat lunak", "Python 3.11", "1 lisensi"]]),
            h(1, "Prosedur Penelitian"), p(t("Alur penelitian ditunjukkan pada "), ref("fig-alur"), t(".")),
            figure("fig-alur", "Diagram alir prosedur penelitian"),
        ]),
        section("chapter_4", [
            h(1, "Hasil Pengamatan"),
            p(t("Data hasil pengamatan disajikan pada "), ref("tab-hasil"), t(". Tabel ini sengaja dibuat panjang untuk menguji "
              "pengulangan judul kolom pada halaman lanjutan.")),
            table("tab-hasil", "Data hasil pengamatan sampel (dummy)", ["No.", "Kode sampel", "Suhu (°C)", "Kelembapan (%)"],
                  long_rows, note="Ket: data fiktif untuk pengujian tabel lintas halaman."),
            h(1, "Pembahasan"), p(t("Sebaran data ditunjukkan pada "), ref("fig-sebaran"), t(".")), p(),
            figure("fig-sebaran", "Sebaran suhu terhadap kelembapan sampel (dimodifikasi dari Kim, 2002)"),
            p(),
        ]),
        section("chapter_5", [
            h(1, "Kesimpulan"), p(),
            h(1, "Saran"), p(),
        ]),
        section("appendix", [p(t("Isi lampiran pertama (dummy)."))], title="Data Mentah Pengamatan"),
        {**section("appendix", [p(t("Isi lampiran kedua (dummy)."))], title="Kode Program Analisis"), "id": "sec-appendix-2"},
        section("biodata", [
            p(t("Nama: Mahasiswa Contoh"), {"type": "hard_break"}, t("Tempat, tanggal lahir: Banda Aceh, 1 Januari 2004"),
              {"type": "hard_break"}, t("Alamat: Jalan Contoh No. 1, Banda Aceh")),
            p(t("Riwayat pendidikan: SD Contoh (2016), SMP Contoh (2019), SMA Contoh (2022).")),
        ]),
    ],
}

refs = [
    {"id": "ref-pan", "type": "article", "title": "Recent advances in synthesis of micro/nano-structured materials",
     "authors": [{"family": "Pan", "given": "Y."}, {"family": "Yuan", "given": "X."}, {"family": "Jiang", "given": "L."}],
     "year": 2018, "journal": "Chemical Engineering Journal", "volume": "354", "pages": "407-431"},
    {"id": "ref-kim", "type": "book", "title": "Contoh buku tunggal",
     "authors": [{"family": "Kim", "given": "J."}], "year": 2002, "publisher": "Penerbit Contoh"},
    {"id": "ref-kimlee", "type": "article", "title": "Contoh artikel dua penulis",
     "authors": [{"family": "Kim", "given": "J."}, {"family": "Lee", "given": "S."}], "year": 2002,
     "journal": "Jurnal Contoh", "volume": "1", "issue": "2", "pages": "10-20"},
    {"id": "ref-miller", "type": "article", "title": "Contoh artikel tiga penulis atau lebih",
     "authors": [{"family": "Miller", "given": "A."}, {"family": "Brown", "given": "B."}, {"family": "Clark", "given": "C."}],
     "year": 2002, "journal": "Jurnal Contoh", "volume": "3", "pages": "1-9", "doi": "10.1234/contoh.2002.001"},
]

if __name__ == "__main__":
    (OUT / "document-fmipa.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "references-fmipa.json").write_text(json.dumps(refs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("ok")
