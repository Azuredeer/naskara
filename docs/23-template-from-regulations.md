# Template dari peraturan resmi — penyusunan manual

| | |
|---|---|
| Status | **Selesai** — tahap a (backend) dan tahap b (tampilan); menunggu review |
| Tanggal | 2026-12-05 |
| Keputusan PO | Template **wajib** didasari peraturan resmi prodi/fakultas/universitas dan **disusun manual oleh admin** (contoh: template FMIPA). **Tanpa AI / API key.** |

## Riwayat keputusan

1. PO meminta template dikonversi otomatis dari dokumen peraturan yang diunggah. Ekstraksi dengan Claude API sempat dibangun (commit `000f69d`) tetapi **belum pernah dijalankan** dengan API sungguhan.
2. PO memutuskan: *"kita tidak menggunakan API key atau AI, kita susun manual saja templatenya yang didasari pada peraturan kampus atau fakultas"*, dan memilih **menghapus seluruh kode AI**: modul ekstraksi, worker `extractor`, dependensi `anthropic`, pengaturan API key, dan skrip uji akurasi. Tidak ada data yang dikirim ke layanan AI.

## Yang dipertahankan (tanpa AI)

| Bagian | Isi |
|---|---|
| `guidelines/sources.py` | Teks per halaman PDF (pypdf) dan deteksi halaman scan; pembacaan style template Word .docx langsung dari XML (margin, kertas, orientasi, font, ukuran, spasi, indentasi, perataan), dengan perlindungan terhadap XML berbahaya (DOCTYPE/ENTITY ditolak, ukuran dibatasi) |
| `guidelines/quotes.py` | Pemeriksaan kutipan aturan terhadap teks PDF: `verified`, `page_corrected` (ditemukan di halaman lain), `unverifiable` (halaman scan), `not_found` |
| `guidelines/rule_help.py` | Kelompok & deskripsi bahasa Indonesia untuk 85 kunci aturan, serta daftar field placeholder untuk teks sampul/pengesahan |
| Migrasi 0011 | `guideline_sources` (beberapa berkas per pedoman), `guideline_rules.source_file_id` & `quote_check`, metode `document_style` (nilai usulan dari style Word) |

## Rencana alat penyusunan manual

1. **Berkas sumber pedoman**: unggah beberapa berkas (PDF panduan/scan, contoh template PDF, template Word) dan lihat berdampingan saat mengisi aturan.
2. **Form aturan berkelompok**: Halaman, Huruf, Paragraf, Judul, Jarak, Nomor halaman, Tabel/Gambar, Sitasi, Abstrak, Sampul, Pengesahan. Setiap nilai disertai halaman dan kutipan, yang langsung diperiksa ke teks PDF.
3. **Usulan dari template Word**: nilai dibaca dari pengaturan dokumen Word dan ditawarkan beserta buktinya; admin memilih "Pakai".
4. **Wizard template baru**: pilih cakupan, jenis dokumen, dan pedoman dasar, dengan opsi mulai dari kerangka template lain (mis. FMIPA). Struktur disalin; setiap aturan tetap harus dikaitkan ke peraturan milik cakupan itu.
5. **Editor struktur visual** sebagai pengganti edit JSON: bagian/bab, urutan, judul, subjudul wajib, dan teks baku halaman sampul/pengesahan/pernyataan.

## Tahap a — backend (selesai)

| Endpoint | Isi |
|---|---|
| `GET/POST /admin/guidelines/{id}/sources` | Daftar dan unggah berkas peraturan resmi: `guideline_pdf` (PDF teks/scan), `template_pdf`, `template_docx`. Jenis dideteksi dari isi berkas; berkas rusak/terkunci ditolak sebelum disimpan; maks. 10 berkas × 50 MB. PDF panduan pertama menjadi PDF utama pedoman. Unggah PDF lama (`/guidelines/{id}/file`) kini juga tercatat sebagai berkas sumber |
| `GET /admin/guideline-sources/{id}/file` | Unduh/tampilkan berkas (PDF inline untuk ditampilkan berdampingan dengan form) |
| `DELETE /admin/guideline-sources/{id}` | Hapus berkas, ditolak (409) bila masih menjadi sumber aturan |
| `GET /admin/guideline-sources/{id}/word-suggestions` | Usulan nilai dari pengaturan template Word (margin, kertas, orientasi, font, ukuran, spasi, indentasi, perataan) beserta buktinya, dan apakah sudah sama dengan aturan yang tercatat. "Pakai" = membuat aturan bermetode `document_style` bersumber berkas Word |
| `POST /admin/guidelines/{id}/rules`, `PATCH /admin/guideline-rules/{id}` | Kini menerima `source_file_id` (harus berkas milik pedoman ini). Kutipan **otomatis diperiksa** ke teks PDF saat disimpan: `verified`, `page_corrected` (nomor halaman dikoreksi otomatis), `not_found`, `unverifiable` (scan); usulan Word → `document_style`. Hasilnya di `quote_check` |
| `POST /admin/guidelines/{id}/check-quote` | Pemeriksaan langsung saat admin mengetik kutipan |
| `GET /admin/rule-help` | Kelompok & arti 85 kunci aturan (bahasa Indonesia) dan field placeholder |
| `GET /templates/section-catalog` | Bagian siap pakai untuk editor struktur: sampul, halaman judul, pengesahan, pernyataan, deklarasi, abstrak (ID/EN), kata pengantar, daftar isi/tabel/gambar/lampiran, bab, daftar pustaka, istilah, lampiran, biodata. Teks baku memakai placeholder (`{faculty}`, `{university}`, …) sehingga tidak terkunci ke satu kampus; logo memakai aset berkunci `logo` |
| `POST /admin/templates/from-guideline` | Template baru dari pedoman: kerangka minimum (halaman judul, pengesahan, daftar isi, Bab 1, daftar pustaka) atau **salinan kerangka template lain** (mis. FMIPA), dengan rujukan halaman/kutipan asal dihapus. Aturan template **otomatis ditautkan** ke aturan pedoman yang sudah dicatat (satu per kunci: status tertinggi, lalu terbaru) |
| `POST /admin/template-versions/{id}/link-guideline` | Tautkan ulang setelah aturan pedoman ditambah atau diperbaiki; tanpa `overwrite`, kunci yang sudah bersumber tidak diubah |

Lainnya:
- Logo USK kini juga terdaftar dengan kunci generik `logo` (`seed-assets`).
- Unggahan PDF pedoman kini **dibaca dulu sebelum disimpan**; PDF rusak atau tanpa halaman ditolak (422). Test lama yang memakai "PDF minimal" palsu diganti PDF sah satu halaman.
- **Bug lama diperbaiki:** `set_rule` menambahkan baris aturan template tanpa status, sehingga autoflush gagal (NOT NULL) ketika aturan baru langsung ditautkan ke pedoman.

**Pengujian:** +6 test. Unggah/daftar/unduh sumber dan validasi; hak akses (approver boleh melihat, tidak boleh mengunggah; mahasiswa 404); pemeriksaan kutipan saat simpan (terverifikasi, halaman dikoreksi 3→5, `not_found`, diperiksa ulang setelah diperbaiki), pemeriksaan langsung; berkas pedoman lain ditolak; usulan Word, "Pakai" → `document_style`; berkas yang dirujuk tidak dapat dihapus; unggah PDF lama tercatat sebagai sumber; panduan aturan (85 kunci) dan katalog; template dari pedoman (salin kerangka FMIPA tanpa rujukan asal, aturan tertaut, tautkan ulang tanpa menimpa, kerangka minimum, approver 403).

## Tahap b — tampilan (selesai)

| Halaman | Isi |
|---|---|
| Admin → Pedoman → *pedoman* → **Susun dari peraturan** (tab bawaan untuk admin; approver langsung ke Daftar & verifikasi) | **Berkas peraturan resmi**: unggah dengan jenis (panduan PDF / contoh template PDF / template Word), daftar dengan jumlah halaman & halaman scan, buka, hapus. **Lembar kerja aturan**: kiri = 85 aturan per kelompok dengan arti bahasa Indonesia, nilai, status, tanda kutipan, pencarian, dan filter "belum diisi". Klik aturan → form (nilai, berkas sumber, halaman, kutipan, catatan). Kutipan **diperiksa saat mengetik** ("Kutipan ditemukan" / "Ditemukan di halaman lain — Pakai halaman ini" / "Kutipan tidak ditemukan" / "Halaman scan"). Kanan = **PDF peraturan** yang melompat ke halaman yang sedang diisi; untuk template Word: **daftar usulan nilai** beserta buktinya dengan tombol **Pakai/Ganti** |
| Tab **Daftar & verifikasi** | Tabel lama (verifikasi/setujui/tolak) + tanda status kutipan; sumber "dari template Word" atau "diekstrak dengan bantuan AI (data awal)" untuk aturan FMIPA lama |
| Admin → Template → **Template baru** | Wizard: pedoman dasar (hanya yang boleh diedit), nama, jenis dokumen, varian, **mulai dari** kerangka minimum atau salinan kerangka template lain. Setelah dibuat: halaman versi menampilkan berapa aturan otomatis ditautkan dan langkah berikutnya |
| Versi template → **Struktur** | **Editor visual** sebagai pengganti JSON. Kiri: urutan bagian dengan ↑ ↓ ✕ dan **+ Tambah bagian** dari katalog (berkelompok; Bab diberi nomor berikutnya dan disisipkan setelah bab terakhir). Kanan: rincian bagian (judul, teks daftar isi, wajib, judul ditetapkan peraturan, nomor halaman, jumlah min/maks, subjudul wajib, **teks baku halaman** sampul/pengesahan/pernyataan dengan isian `{field}`, data mahasiswa yang wajib, **dasar di peraturan**: halaman & kutipan). Kesalahan validasi server ditampilkan per butir. Edit JSON tetap ada sebagai opsi lanjutan |
| Versi template → **Aturan** | Tombol **Tautkan dari pedoman** (opsional: ganti yang sudah bersumber) |

**Pengujian:** TypeScript & ESLint bersih; Vitest 23 lulus; e2e 01 (admin, termasuk approver menyetujui 85 aturan) dan 03 (unggah PDF pedoman) tetap lulus. E2E baru `09-manual-template.spec.ts`: (1) buat pedoman → unggah PDF peraturan (12 hlm., tampil berdampingan) → isi "jumlah kata maksimal abstrak" dengan halaman salah → tanda "Ditemukan di halaman lain" → simpan → "halaman diperbaiki"; kutipan karangan → "Kutipan tidak ditemukan". (2) Template baru dari pedoman dengan salinan kerangka FMIPA → "1 aturan otomatis ditautkan" → ubah judul Bab I, catat dasarnya, tambah bab baru → simpan → tetap ada setelah dimuat ulang.

## Tambahan: periksa semua kutipan sekaligus

Tombol **Periksa semua kutipan** pada setiap berkas PDF (`POST /admin/guideline-sources/{id}/link-rules`) menautkan semua aturan yang **belum punya berkas sumber** tetapi sudah berkutipan, misalnya 85 aturan data awal FMIPA, ke PDF tersebut dan memeriksa kutipannya sekaligus. Nilai dan status verifikasi tidak berubah; yang ditambahkan hanya rujukan berkas dan hasil pemeriksaan. Nomor halaman disimpan sebagai **halaman fisik PDF**.

Perbaikan pengecek kutipan:
- **Elipsis** (`...` / `…`) dipahami sebagai bagian yang dilewati: setiap potongan harus ada di halaman yang sama, persis, dan berurutan. Toleransi spasi/pemenggalan hanya untuk kutipan utuh.
- `page_offset` (halaman tercetak → fisik) tersedia bila pedoman mencatat `printed_page_offset`.

**Hasil pada data FMIPA asli** (85 aturan vs `_PANDUAN TA-TESIS 2024_Final.pdf`, 152 hlm.):

| | Sebelum perbaikan elipsis | Sesudah |
|---|---|---|
| Ditemukan, halaman disesuaikan ke halaman PDF | 73 | 81 |
| Tidak ditemukan | 11 | **3** |
| Halaman scan | 1 | 1 |

- Data awal memakai nomor halaman **tercetak**. Selisih ke halaman PDF **tidak seragam** (isi +14, lampiran +12), sehingga pencarian halaman terdekat lebih tepat daripada satu angka selisih.
- Tiga yang tidak ditemukan memang bukan kutipan persis dan perlu dibetulkan admin: `lists.page_column_header` ("DAFTAR ISI / Halaman"), `lists.toc_chapter_page_numbers` (berisi catatan dalam kurung), `lists.toc_title` (karakter rusak "�" di data awal).

**Bug tampilan diperbaiki:** form aturan di-mount ulang setelah aturan baru tersimpan (key berisi id), sehingga pesan "halaman diperbaiki" kadang hilang. Kini key = kunci aturan, dan kolom halaman diperbarui ke halaman hasil koreksi server.

**Pengujian:** API +2 test (tautkan & periksa sekaligus: verifikasi tidak dibatalkan, aturan tanpa kutipan dilewati, idempoten, template Word ditolak, approver 403; elipsis berurutan & selisih halaman). E2E `09` +1 skenario dengan PDF panduan FMIPA asli (152 hlm.): tombol → ringkasan memuat `lists.toc_title`; dijalankan ulang → "sudah tertaut".

## Tambahan: struktur dari contoh PDF

`POST /admin/templates/structure-from-pdf` (khusus template_admin dan super_admin) menerima contoh PDF, yaitu TA
yang diterima atau template resmi, lalu mengembalikan usulan `structure` beserta `findings`, `notes`, dan `errors`.
Usulan dibaca dari DAFTAR ISI, atau dari judul halaman bila tidak ada daftar isi
(`app/modules/templates/pdf_structure.py`). Endpoint tidak menyimpan apa pun: admin meninjau usulan di editor
struktur dan menyimpannya lewat `PUT …/structure`, yang memakai validasi yang sama. Nilai format tetap berasal dari
aturan pedoman. PDF hanya menentukan urutan bagian, judul bab, dan subjudul awal.

