# Template dari peraturan resmi — penyusunan manual

| | |
|---|---|
| Status | Tahap a (backend) selesai — menunggu review; tahap b (tampilan) berikutnya |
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
