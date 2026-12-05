# Inventaris Aturan — Panduan TA/Tesis FMIPA USK 2024

| | |
|---|---|
| Sumber utama | `template/_PANDUAN TA-TESIS 2024_Final.pdf` — *Panduan Tugas Akhir dan Tesis FMIPA USK*, 152 hlm., ditetapkan Rapat Pleno Senat Akademik FMIPA, sambutan Dekan 31 Oktober 2024 |
| Sumber pendamping | `template/template TA 2024.pdf` — 12 hlm., isinya identik dengan Lampiran 7–17 panduan (hlm. 101–112) |
| Tingkat | **Fakultas (FMIPA)**. Berlaku untuk semua prodi FMIPA; bentuk TA "disesuaikan dengan ketentuan yang berlaku di masing-masing prodi" (hlm. 2) |
| Menggantikan | Keputusan Dekan FMIPA No. 8 Tahun 2019 (hlm. viii) |
| Status semua aturan di bawah | **`extracted`**: dibaca dan diinterpretasi oleh AI, **belum diverifikasi** reviewer manusia (ADR-004). Tidak boleh dipakai untuk template *published* sebelum diverifikasi dan disetujui |

**Konvensi halaman.** "hlm." = nomor halaman tercetak di panduan. Untuk Bab V, halaman PDF = hlm. + 14 (contoh: hlm. 50 = halaman PDF 64). Lampiran hlm. 101–112 juga ada di file template (halaman PDF 1–12).

**Kolom keyakinan:** **Tinggi** = tertulis eksplisit. **Sedang** = disimpulkan dari contoh. **Rendah** = tidak disebut atau ada konflik (lihat §3).

---

## 1. Aturan yang dapat dipetakan ke rule registry

### 1.1 Halaman

| Rule key | Nilai hasil interpretasi | Hlm. | Kutipan sumber | Keyakinan |
|---|---|---|---|---|
| `page.paper_size` | A4 | 50 | "kertas putih berukuran A4 (210 x 297 mm) 80 gsm" | Tinggi |
| `page.orientation` | portrait (tabel boleh melintang) | 55 | "Tabel dapat ditempatkan membujur atau melintang (tergantung ukurannya)" | Sedang — orientasi naskah tidak disebut eksplisit |
| `page.margin_left` | 3,5 cm | 50 | "Margin kiri = 3,50 cm" | Tinggi |
| `page.margin_top` | 3 cm | 51 | "Margin atas = 3,00 cm" | Tinggi |
| `page.margin_right` | 3 cm | 51 | "Margin kanan = 3,00 cm" | Tinggi |
| `page.margin_bottom` | 3 cm | 51 | "Margin bawah = 3,00 cm" | Tinggi |

Catatan: kalimat pengantarnya "Pengetikan **diupayakan** memenuhi batas-batas margin berikut" (hlm. 50).

### 1.2 Tipografi & paragraf

| Rule key | Nilai | Hlm. | Kutipan sumber | Keyakinan |
|---|---|---|---|---|
| `typography.font_family` | Times New Roman | 50 | "Times New Roman ukuran 12 poin. Seluruh bagian Pembuka, Isi dan Penutup diketik menggunakan huruf yang sama" | Tinggi (lihat K10: lisensi font) |
| `typography.font_size` | 12 pt | 50 | idem | Tinggi |
| `typography.line_spacing` | 1,5 spasi | 51 | "Seluruh Bagian Isi diketik dengan jarak 1,5 spasi" | Tinggi (K11 terkalibrasi di M7: 20,7 pt untuk 12 pt) |
| `paragraph.alignment` | justify | 53 | "Pengetikan dalam suatu paragraf harus rata kiri-kanan (justify)" | Tinggi |
| `paragraph.first_line_indent` | 1,25 cm | 53 | "Paragraf baru dimulai dengan jarak 1,25 cm dari margin kiri" | Tinggi |
| `paragraph.space_after` | 0 (jarak antarparagraf = spasi baris biasa) | 53 | "Jarak antara baris terakhir suatu paragraf dan paragraf berikutnya adalah sama 1,5 spasi" | Sedang |
| `paragraph.indent_after_heading` | ya | 53 | Tidak ada pengecualian untuk paragraf pertama setelah judul | Sedang |

Pengecualian spasi (hlm. 51), perlu rule baru per elemen:

| Elemen | Spasi |
|---|---|
| Abstrak (Indonesia & Inggris) | 1 |
| Daftar isi | 1, antarbab 2 |
| Judul tabel / keterangan gambar lebih dari 1 baris | 1 |
| Isi tabel / isi lampiran | 1–1,5 (hlm. 56: "1-2 spasi") |
| Nomor bab ke judul bab | 1 |
| Judul bab ke baris pertama / subjudul | 3 × 1,5 |
| Subjudul / subsubjudul lebih dari 1 baris | 1 |
| Akhir paragraf ke subjudul baru | 2 × 1,5 ("tiga spasi", hlm. 52) |
| Akhir keterangan tabel/gambar ke paragraf berikutnya | 2 × 1,5 |
| Kutipan lebih dari 5 baris | 1, menjorok 1,25 cm (hlm. 53) |
| Daftar kepustakaan | 1, *hanging indent* 1,25 cm |

### 1.3 Judul

| Rule key | Nilai | Hlm. | Kutipan sumber | Keyakinan |
|---|---|---|---|---|
| `heading.chapter.label_prefix` | "BAB" | 41, 108 | "BAB I PENDAHULUAN … BAB V KESIMPULAN DAN SARAN" | Tinggi |
| `heading.chapter.number_style` | roman_upper | 41, 108 | idem | Tinggi |
| `heading.chapter.font_size` | 14 pt | 52 | "Judul bab diketik dengan huruf Times New Roman ukuran 14 poin, kapital dan ditebalkan" | Tinggi |
| *(baru)* `heading.chapter.case` | UPPERCASE | 52 | idem | Tinggi |
| *(baru)* `heading.chapter.bold` | ya | 52 | idem | Tinggi |
| `heading.chapter.alignment` | center | 1 (contoh "BAB I / KETENTUAN UMUM") | Tidak disebut di teks aturan | **Rendah** (K4) |
| `heading.section.font_size` | 12 pt | 52 | "Subjudul diketik dengan huruf Times New Roman ukuran 12 poin, kapital dan ditebalkan" | Tinggi |
| *(baru)* `heading.section.case` | UPPERCASE | 52 | idem | Tinggi |
| *(baru)* `heading.subsection.case` | huruf awal kapital saja (*sentence case*) | 52 | "Hanya huruf pertama pada kata pertama yang diketik dengan huruf kapital" | Tinggi; tidak bisa diubah otomatis (nama diri), jadi berupa peringatan validasi |
| *(baru)* nomor subjudul | "1.1", tanpa titik akhir | 52 | "dimulai dengan nomor bab diikuti oleh tanda baca titik dan dilanjutkan dengan nomor urut subjudul" | **Rendah** (K3) |
| `heading.numbering_depth` | 3 (bab, subjudul, subsubjudul) | 52 | Tidak ada tingkat keempat | Sedang |
| *(baru)* judul tidak diakhiri titik | — | 52 | "Subjudul tidak diakhiri dengan tanda baca titik" | Tinggi; aturan validasi |
| *(baru)* subjudul rata kiri, baris lanjutan *hanging* | — | 52 | "dimulai dari margin kiri … dimulai di bawah huruf pertama baris di atasnya" | Tinggi |

### 1.4 Penomoran halaman

| Rule key | Nilai | Hlm. | Kutipan sumber | Keyakinan |
|---|---|---|---|---|
| `pagination.front_matter_style` | roman_lower | 51 | "angka Romawi kecil (i, ii, iii dst.)" | Tinggi |
| *(baru)* posisi nomor bagian pembuka | bottom_center | 51 | "ditempatkan di bagian tengah bawah, dengan footer 2,0 cm" | Tinggi |
| `pagination.main_matter_style` | arabic | 51 | "Seluruh Bagian Isi dan Bagian Penutup … angka Arab" | Tinggi |
| *(baru)* posisi nomor isi & penutup | bottom_right | 51 | "ditempatkan di bagian kanan bawah, dengan footer 2,0 cm" | Tinggi |
| *(baru)* `pagination.footer_distance` | 2,0 cm | 51 | idem | Tinggi |
| *(baru)* halaman dihitung tapi nomor disembunyikan | Halaman Judul (i), Pengesahan (ii) | 45–46 | "memiliki penomoran halaman (nomor i) namun tidak dicantumkan, dan tetap dihitung" | Tinggi |
| *(baru)* sampul tanpa nomor | — | 45 | "Sampul tidak memiliki nomor halaman" | Tinggi |

### 1.5 Tabel, gambar, persamaan

| Rule key | Nilai | Hlm. | Kutipan sumber | Keyakinan |
|---|---|---|---|---|
| `caption.table.label` | "Tabel" | 54 | contoh "Tabel 2.1." | Tinggi |
| `caption.table.position` | above | 54 | "Judul tabel ditempatkan di atas tabel" | Tinggi |
| `caption.figure.label` | "Gambar" | 56 | contoh "Gambar 2.3." | Tinggi |
| `caption.figure.position` | below | 56 | "ditempatkan 1,5 spasi di bawah gambar" | Tinggi |
| `numbering.float_scope` | per_chapter | 47, 54 | "tabel pertama di Bab II diberi penomoran Tabel 2.1" | Tinggi |
| `caption.label_separator` | period ("Tabel 2.1. Judul") | 54 | "nomor urut tabel yang diakhiri dengan tanda baca titik" | Tinggi |
| *(baru)* perataan caption | 1 baris: tengah; lebih dari 1 baris: rata kiri, baris lanjutan *hanging*, spasi 1 | 54, 56 | "judul tabel yang hanya memiliki satu baris diketik rata tengah … lebih dari satu baris diketik rata kiri" | Tinggi |
| *(baru)* gaya caption | huruf kecil kecuali huruf awal, tidak tebal, tanpa titik akhir | 54, 56 | "ditulis dengan huruf kecil (kecuali huruf awal), tidak dicetak tebal, dan tidak diakhiri dengan tanda titik" | Tinggi; label tidak tebal, isi dicek validasi |
| *(baru)* keterangan/sumber tabel | di bawah tabel, 1 spasi, 10 pt | 56 | "langsung ditulis di bawah tabel dengan jarak dan ketikan satu spasi … ukuran 10 point" | Tinggi; butuh field schema baru |
| *(baru)* tabel lintas halaman | judul kolom diulang | 56 | "dengan mengulangi bagian judul kolom tabel" | Tinggi; butuh `longtable` |
| *(baru)* jarak sebelum/sesudah tabel | 3 spasi | 56 | "Jarak paragraf terakhir teks yang mendahului judul tabel adalah tiga spasi" | Tinggi |
| *(baru)* sumber gambar | di akhir keterangan, dalam kurung; "dimodifikasi dari" | 56 | "sumbernya harus disebutkan di akhir keterangan gambar dan ditempatkan dalam tanda kurung" | Tinggi; cukup ditulis di teks caption |
| *(baru)* resolusi gambar pindaian | minimal 300 dpi | 57 | "disarankan untuk dipindai … ukuran minimum 300 dpi" | Tinggi; peringatan validasi |
| *(baru)* ilustrasi di tengah, tidak melewati margin | — | 55, 58 | "ditempatkan di tengah-tengah halaman dan tidak keluar dari margin" | Tinggi |
| *(baru)* `equation.alignment` | rata kiri, menjorok 1,5 cm | 58 | "Semua persamaan matematika ditulis dengan tabulasi 1,5 cm dari kiri" | Tinggi |
| *(baru)* `equation.numbering` | wajib bernomor, "(bab.n)", rata kanan | 58–59 | "harus mempunyai nomor yang diletakkan di sebelahnya dan rata kanan" | Tinggi |

### 1.6 Sitasi & daftar kepustakaan

| Rule key | Nilai | Hlm. | Kutipan sumber | Keyakinan |
|---|---|---|---|---|
| `citation.style` | APA | 59 | "Penulisan Daftar Kepustakaan mengacu pada APA (American Psychological Association) style" | Tinggi (lihat K5: versi APA) |
| *(baru)* sitasi dalam teks | (Kim, 2002) · Kim and Lee (2002) · Miller et al. (2002) · 2002a/2002b | 53–54 | contoh eksplisit | Tinggi, tetapi berbeda dari APA 7 (K5) |
| `bibliography.title` | "DAFTAR KEPUSTAKAAN" | 49, 108 | "Daftar Kepustakaan"; contoh daftar isi "DAFTAR KEPUSTAKAAN" | Tinggi |
| *(baru)* urutan | alfabetis | 50 | "Daftar Kepustakaan disusun secara alfabetik" | Tinggi |
| *(baru)* spasi & indent | 1 spasi, *hanging* 1,25 cm | 51 | "Sumber bacaan pada Daftar Kepustakaan (1 spasi), dengan indentation 1,25 cm pada baris kedua dan seterusnya" | Tinggi |
| *(baru)* hanya yang dirujuk | — | 49 | "daftar artikel atau tulisan yang dirujuk secara langsung" | Tinggi (sudah begitu di PoC) |
| *(saran)* reference manager | EndNote/Mendeley/Zotero | 59 | "disarankan menggunakan reference manager software" | Fitur impor BibTeX/RIS |
| *(saran)* sumber web | hanya yang berpengarang; hindari Wikipedia | 59–61 | "Hanya diperkenankan mengutip informasi yang memiliki pengarang" | Peringatan validasi |

### 1.7 Daftar & lampiran

| Rule key | Nilai | Hlm. | Kutipan sumber | Keyakinan |
|---|---|---|---|---|
| `lists.toc_title` | "DAFTAR ISI" (+ tajuk kolom "Halaman") | 108 | Lampiran 13 | Tinggi |
| `lists.lot_title` | "DAFTAR TABEL" | 108 | idem | Tinggi |
| `lists.lof_title` | "DAFTAR GAMBAR" | 108 | idem | Tinggi |
| *(baru)* `lists.lol_title` | "DAFTAR LAMPIRAN" | 47, 108 | idem | Tinggi; daftar baru |
| *(baru)* syarat daftar tabel/gambar | hanya jika lebih dari 2 tabel/gambar | 47 | "tidak selalu diperlukan kecuali bila naskah memiliki lebih dari dua tabel/gambar" | Tinggi |
| `heading.appendix.label_prefix` | "Lampiran" | 47, 50 | "Lampiran 1. <Judul Lampiran>" | Tinggi |
| *(baru)* nomor lampiran | arabic + titik ("Lampiran 1."), sudut kiri atas | 47, 50 | "diberi nomor urut dengan angka Arab … ditulis di sudut kiri atas" | Tinggi; PoC masih memakai "LAMPIRAN A" |

### 1.8 Halaman awal (Lampiran 7–13, hlm. 101–108)

| Halaman | Spesifikasi | Hlm. |
|---|---|---|
| Sampul / Halaman Judul | JUDUL 18–20 pt bold kapital tengah, 4 spasi dari margin atas → jenis dokumen 16 pt bold kapital, 3 spasi → "Diajukan untuk …" 12 pt, 3 spasi → "Oleh:" 14 pt, 3 spasi → NAMA LENGKAP / NPM 14 pt bold kapital bergaris bawah → logo USK hitam di tengah → PROGRAM STUDI … DEPARTEMEN … / FAKULTAS MATEMATIKA DAN ILMU PENGETAHUAN ALAM / UNIVERSITAS SYIAH KUALA, BANDA ACEH / BULAN, TAHUN 14 pt bold kapital, pada margin bawah | 101 |
| Pengesahan | "PENGESAHAN" 16 pt (2 spasi dari atas) → judul ID 16–18 pt → judul EN 16–18 pt (laporan saja) → "Oleh" 14 pt → Nama/NPM/Prodi 12 pt menjorok 3,5 cm → Pembimbing I & II (nama, NIP) → Dekan FMIPA & Koordinator Prodi (nama, NIP) → tanggal lulus & disahkan di margin bawah. Proposal: tanpa Dekan, kaprodi di tengah | 102 |
| Pernyataan Bebas Plagiasi | teks baku + identitas (nama, TTL, NPM, prodi, fakultas, judul); laporan saja | 103 |
| Deklarasi | opsional (hibah/ide dosen) | 104 |
| Abstrak / Abstract | judul 14 pt bold kapital, 2 spasi dari atas; isi 12 pt justify, 3 spasi dari judul, ≤ 250 kata, 1 spasi; "Kata kunci:" 4–6 kata, 1 spasi setelah isi | 105–106, 46 |
| Kata Pengantar | judul 14 pt bold kapital, 2 spasi dari atas; ditutup tempat, tanggal, nama, NPM | 107 |
| Daftar Isi | memuat halaman awal (Halaman Judul … Daftar Lampiran) dengan nomor romawi; bab dengan subjudul menjorok | 108 |
| Biodata | identitas, orang tua, riwayat pendidikan, karya tulis | 110 |

---

## 2. Struktur dokumen

### 2.1 Laporan TA/Tesis — penelitian empiris (hlm. 41, 45)

| Bagian | Komponen | Wajib? | Jenis di sistem |
|---|---|---|---|
| Pembuka | Sampul | Ya (laporan) | generated (metadata) |
| | Halaman Judul | Ya | generated (metadata) |
| | Halaman Pengesahan | Ya | generated (metadata + pejabat) |
| | Pernyataan Bebas Plagiasi | Laporan saja | generated (teks baku) |
| | Deklarasi | Opsional | editable / teks baku |
| | Abstrak, Abstract | Laporan saja | editable + kata kunci |
| | Kata Pengantar | Ya | editable |
| | Daftar Isi | Ya | generated |
| | Daftar Tabel / Gambar | Jika lebih dari 2 | generated (bersyarat) |
| | Daftar Lampiran | Jika ada | generated |
| Isi | BAB I PENDAHULUAN (1.1 Latar Belakang, 1.2 Rumusan Masalah, 1.3 Tujuan Penelitian, 1.4 Hipotesis *jika ada*, 1.5 Manfaat Penelitian) | Ya | editable, subjudul bawaan |
| | BAB II TINJAUAN KEPUSTAKAAN | Ya | editable |
| | BAB III METODE PENELITIAN (3.1 Tempat dan Waktu, 3.2 Jadwal *proposal*, 3.3 Alat dan Bahan, 3.4 Prosedur, 3.5 Rincian Biaya *proposal*) | Ya | editable |
| | BAB IV HASIL DAN PEMBAHASAN | Laporan | editable |
| | BAB V KESIMPULAN DAN SARAN | Laporan | editable |
| Penutup | Daftar Kepustakaan | Ya | generated |
| | Daftar Istilah | Jika ada | editable / generated |
| | Lampiran | Jika ada | editable, bernomor arabic |
| | Riwayat Hidup / Biodata | Laporan saja | generated (form) |

### 2.2 Varian lain

- **Studi literatur** (hlm. 42): tanpa BAB III Metode. BAB III = Hasil dan Pembahasan, BAB IV = Kesimpulan dan Saran.
- **Proposal Penelitian** (hlm. 41, 45): tanpa sampul khusus, plagiasi, deklarasi, abstrak, Bab IV–V, dan riwayat hidup. Ada jadwal dan rincian biaya di Bab III.
- **Rekognisi** (hlm. 44): isi berupa deskripsi alternatif pengganti TA dan luarannya.
- **Tesis (S2)**: struktur sama dengan TA. Perbedaannya di administrasi dan jenis dokumen pada halaman judul.

Artinya, satu pedoman fakultas menghasilkan beberapa **template version** (jenis dokumen × bentuk penelitian) yang berbagi aturan format yang sama. Ini kasus pewarisan aturan yang dirancang di ADR-005.

---

## 3. Konflik & ambiguitas yang perlu diputuskan pemilik pedoman

| # | Masalah | Lokasi | Usulan sementara |
|---|---|---|---|
| **K1** | Urutan **Abstrak vs Kata Pengantar**: tabel sistematika menaruh Abstrak dulu, contoh Daftar Isi menaruh Kata Pengantar dulu | hlm. 41, 45 vs 108 | Ikuti teks aturan (hlm. 45): Abstrak → Kata Pengantar |
| **K2** | **Abstract (Inggris)**: "ditempatkan pada halaman yang berbeda" vs "dimulai 6 spasi dari kata kunci Abstrak" (yang berarti satu halaman) | hlm. 46 vs 106 | Halaman berbeda (teks aturan) |
| **K3** | **Titik setelah nomor subjudul**: aturan "1.1" vs contoh Daftar Isi "1.1." (hlm. 41 bahkan mencampur "1.1" dan "1.2.") | hlm. 52 vs 108 | "1.1" (teks aturan) |
| **K4** | **Perataan judul bab** tidak disebut | hlm. 52 | Tengah (sesuai contoh di panduan sendiri) |
| **K5** | **Versi APA**: contoh sitasi memakai "Kim and Lee" dan "(Kim, 2002)". APA 7 memakai "&" di dalam kurung. Contoh daftar pustaka juga tidak konsisten dengan APA 7 (mis. buku "Wellesley Cambridge Press, London UK") | hlm. 53–54, 59–60 | APA 7 (paket `biblatex-apa`) dengan kata sambung disesuaikan jadi "and" seperti contoh. Perlu konfirmasi |
| K6 | Rujukan nomor lampiran di teks salah (Sampul "Lampiran 5", Pengesahan "Lampiran 6", dst.; seharusnya 7, 8, 9, 10, 12, 14) | hlm. 45–49 | Hanya ralat, tidak memengaruhi sistem |
| **K7** | **Daftar Singkatan** disebut di urutan pembuka, tetapi tidak ada di tabel sistematika; tabel memakai **Daftar Istilah** di bagian penutup | hlm. 45 vs 41 | Daftar Istilah di penutup; Daftar Singkatan ditunda |
| K8 | Judul bab "dapat menggunakan huruf dan ukuran sesuai kebutuhan" vs "14 poin" | hlm. 50 vs 52 | 14 pt |
| **K9** | Apakah **sampul** ikut di PDF? Sampul dicetak di karton coklat muda, formatnya sama dengan halaman judul | hlm. 45 | PDF mulai dari Halaman Judul; sampul jadi opsi ekspor terpisah |
| **K10** | **Times New Roman** berlisensi Microsoft. Di server Linux perlu lisensi, atau pakai klon metrik TeX Gyre Termes / Liberation Serif | hlm. 50 | TeX Gyre Termes (metrik sama, bebas). Perlu persetujuan |
| **K11** | "1,5 spasi" adalah konsep Word. `\setstretch{1.5}` di LaTeX menghasilkan jarak baris sedikit berbeda | hlm. 51 | Kalibrasi terhadap contoh skripsi yang sudah disetujui (*golden document*) |
| K12 | Nilai berupa rentang: judul sampul 18–20 pt, judul pengesahan 16–18 pt, isi tabel 1–2 spasi | hlm. 101–102, 56 | Admin template memilih satu nilai; provenance mencatat "rentang dari pedoman" |
| K13 | Aturan tingkat prodi: "disesuaikan dengan ketentuan yang berlaku di masing-masing prodi" | hlm. 2 | Perlu dicek apakah prodi pilot punya aturan tambahan |
| K14 | Halaman "template TA 2024.pdf" mulai di x = 4 cm, sedangkan teks pedoman menyebut margin kiri 3,50 cm | hlm. 50; template | Pakai aturan tertulis (3,5 cm); dikonfirmasi koordinator TA saat verifikasi `page.margin_left` (M7) |

---

### 3.1 Keputusan sementara product owner (2026-12-04)

Product owner menyetujui **semua usulan sementara** di tabel §3 (K1–K13) dan menetapkan pilot **Laporan TA (S1) penelitian empiris**. Keputusan ini dicatat di `source.note` tiap rule pada template draft. Status rule tetap `extracted`: keputusan product owner **bukan** verifikasi oleh pemilik pedoman. Verifikasi oleh koordinator TA prodi pilot tetap diperlukan sebelum publikasi.

Prodi pilot belum ditentukan. Pedoman berlaku untuk seluruh FMIPA, jadi template draft berlaku untuk semua prodi FMIPA sampai ada aturan tambahan prodi (K13).

## 4. Analisis celah: apa yang belum didukung sistem PoC

| Kebutuhan pedoman | Status PoC | Perubahan yang dibutuhkan |
|---|---|---|
| Posisi nomor halaman berbeda untuk pembuka (tengah) dan isi (kanan); jarak footer 2 cm | Satu posisi untuk semua | Rule baru + layout pack |
| Halaman judul & pengesahan dihitung tapi nomornya disembunyikan | Belum | Atribut `hide_page_number` di structure item |
| Judul bab & subjudul otomatis KAPITAL | Belum | Rule `heading.*.case` |
| Jarak sebelum/sesudah judul, caption, tabel (dalam satuan "spasi") | Default pack | ±10 rule spasi baru, dalam satuan "kelipatan spasi baris" |
| Persamaan rata kiri menjorok 1,5 cm, wajib bernomor | Rata tengah, boleh tak bernomor | Rule `equation.alignment/indent/numbering` + validasi |
| Caption: 1 baris di tengah, lebih dari 1 baris rata kiri *hanging*, spasi 1, label tidak tebal | Sebagian (default `caption`) | Rule caption + layout pack |
| Keterangan/sumber tabel 10 pt di bawah tabel | Tidak ada field | Schema: `table.attrs.note` |
| Tabel lintas halaman dengan judul kolom berulang | Tidak (float `table`) | Renderer: `longtable` |
| Lampiran "Lampiran 1." (arabic) + Daftar Lampiran | "LAMPIRAN A", tanpa daftar | Rule `heading.appendix.number_style` + generated `list_of_appendices` |
| Daftar tabel/gambar hanya jika lebih dari 2 | Selalu | Atribut `min_items` pada generated item |
| APA + "and" + *hanging indent* 1,25 cm + 1 spasi | authoryear/numeric | `biblatex-apa` (sudah terpasang) + kustomisasi string |
| Halaman Pengesahan, Plagiasi, Deklarasi, Kata Pengantar, Biodata | Hanya sampul DUMMY | Jenis section baru: *form* (dari metadata) dan teks baku |
| Metadata: NPM, prodi, departemen, judul EN, pembimbing I/II + NIP, dekan, kaprodi, tanggal lulus/sah, kata kunci ID/EN, biodata | Sebagian | Perluas `metadata` di document schema |
| Validasi isi: abstrak ≤ 250 kata, kata kunci 4–6, caption/judul tanpa titik akhir, gambar ≥ 300 dpi, maksimal 3 tingkat judul | Belum | Aturan validasi (peringatan vs error) |
| Logo USK hitam | Tidak ada | Aset resmi dari pihak USK |
| Varian dokumen (proposal / laporan, empiris / studi literatur) | Satu structure | Beberapa template version, berbagi aturan (ADR-005) |

---

## 5. Usulan langkah berikutnya

1. **Verifikasi** inventaris ini oleh orang yang berwenang (koordinator TA prodi pilot), terutama K1–K5, K7, K9, K10. Setelah itu status aturan naik dari `extracted` → `verified` → `approved`.
2. Tentukan **prodi pilot** (di lingkungan FMIPA) dan **jenis dokumen pilot**.
3. Minta 2–3 **contoh TA yang sudah disahkan** dari prodi pilot sebagai *golden document* (untuk K11 dan uji visual).
4. Perluas rule registry, document schema, dan layout pack sesuai §4, lalu buat **template FMIPA draft** (status `extracted`, belum bisa dipublikasikan).
