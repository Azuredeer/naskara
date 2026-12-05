# Template dari peraturan resmi — penyusunan manual

| | |
|---|---|
| Status | Dalam pengerjaan |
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
