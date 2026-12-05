# Laporan R1a — Template dari peraturan resmi (backend)

| | |
|---|---|
| Status | **Selesai — menunggu review**; uji akurasi dengan Claude API sungguhan **belum dijalankan** (butuh API key & izin biaya) |
| Tanggal | 2026-12-05 |
| Keputusan PO | Template **wajib** didasari dokumen resmi prodi/fakultas/universitas yang diunggah, lalu dikonversi otomatis. Ekstraksi memakai **Claude API** dengan kutipan + halaman; hasilnya **draf yang diverifikasi prodi** sebelum terbit. Input: PDF panduan, PDF hasil scan, contoh template PDF, template Word .docx |

## 1. Alur

```
Unggah (cakupan + jenis dokumen + 1–6 berkas)
  → baca berkas di server: teks per halaman PDF, halaman scan, style .docx   (berkas rusak/terkunci ditolak sebelum ada biaya)
  → antrean "extraction" → worker extractor → Claude API (satu permintaan, output terstruktur)
  → verifikasi kutipan ke teks berkas → validasi nilai ke rule registry → gabung dengan fakta style Word
  → pedoman (draf) + aturan bersumber + isu + template draf
  → [R1b] peninjau memverifikasi tiap aturan → terbit (alur M3)
```

## 2. Komponen (`app/modules/extraction/`)

| Berkas | Isi |
|---|---|
| `sources.py` | **PDF**: teks per halaman (pypdf); halaman dengan < 40 karakter dianggap **scan**. Claude tetap membacanya dari gambar halaman, tetapi kutipannya ditandai "tidak dapat diverifikasi otomatis". PDF terkunci kata sandi ditolak. **.docx**: dibaca langsung dari XML, **tanpa AI**: margin, ukuran kertas, orientasi, font (Times New Roman → TeX Gyre Termes, dst.), ukuran huruf, spasi baris, spasi setelah paragraf, indentasi baris pertama, perataan; plus teks dengan nama style. XML berisi DOCTYPE/ENTITY ditolak (mencegah serangan entitas XML), ukuran XML dibatasi |
| `guide.py` | Arti tiap kunci rule registry (85) dan bentuk nilainya, untuk prompt dan peninjau |
| `claude.py` | Model **Claude Opus 5.5**, streaming (dokumen panjang aman dari timeout), effort `high`, **output terstruktur** (skema Pydantic → JSON Schema), **fallback sisi server** (`fallbacks: "default"`) bila model utama menolak, prompt caching. PDF dikirim sebagai blok dokumen (teks + gambar halaman); .docx sebagai teks + fakta style. Error SDK dipetakan ke kode yang jelas (`AI_AUTH`, `AI_RATE_LIMIT`, `AI_UNAVAILABLE`, `AI_REFUSED`, `AI_TRUNCATED`, …). Token & estimasi biaya dicatat |
| `verify.py` | **Pengaman terhadap kutipan karangan**: setiap kutipan dicari di teks halaman yang disebut (toleran terhadap spasi, pemenggalan, huruf besar). Status: `verified`, `page_corrected` (ditemukan di halaman lain; nomor halaman diperbaiki), `unverifiable` (scan), `not_found` (keyakinan diturunkan ke ≤ 0,3 dan ditandai) |
| `builder.py` | Nilai divalidasi ke registry; nilai tidak sah dikosongkan dengan alasan. Nilai ganda yang berbeda → isu. Fakta style Word mengisi aturan yang tidak disebut panduan; bila **bertentangan, teks panduan menang** + isu. **Aturan wajib yang tidak ditemukan dibuat kosong** (`unknown`), sehingga template tidak dapat diterbitkan sebelum diisi dari peraturan resmi; tidak ada nilai yang dikarang. Struktur (urutan halaman & bab, teks baku sampul/pengesahan/pernyataan dengan placeholder metadata) dirapikan dan divalidasi ke `template.schema.json` |
| `service.py` | Validasi unggahan (jenis berkas dari isi, bukan nama; total PDF ≤ 22 MB dan ≤ 600 halaman sesuai batas Claude API; maks. 6 berkas); hak akses **template_admin di cakupan itu**; penyimpanan berkas; pembuatan pedoman, aturan, isu, dan **template draf via `import_snapshot`** (versi naik otomatis bila diimpor ulang). Panggilan Claude berjalan **tanpa transaksi DB terbuka**. Ekstraksi gagal bisa diulang |

## 3. Data (migrasi 0011)

- `guideline_sources`: berkas-berkas dasar sebuah pedoman (urutan, jenis, halaman, jumlah halaman scan).
- `extraction_runs`: status, model, request id, token, **biaya (USD)**, ringkasan (aturan ditemukan, kosong, dari style Word, status kutipan, isu, jumlah bagian), template yang dibuat, dan error.
- `guideline_rules.source_file_id` dan `quote_check`, agar peninjau bisa membuka berkas dan halaman yang tepat.
- Metode ekstraksi baru `document_style`.

## 4. API

| Endpoint | Isi |
|---|---|
| `GET /admin/guideline-imports/options` | Aktif/tidak, batas berkas, jenis dokumen |
| `POST /admin/guideline-imports` | multipart: `title`, `scope_type`/`scope_id`, `document_type`, `variant`, `kinds[]`, `files[]` → 202 + status ekstraksi |
| `GET /admin/extraction-runs/{id}` | Progres & hasil (untuk polling UI) |
| `GET /admin/guidelines/{id}/extraction-runs` | Riwayat ekstraksi |
| `POST /admin/extraction-runs/{id}/retry` | Ulang ekstraksi yang gagal |

## 5. Infrastruktur & keamanan

- **Worker `extractor`** baru (image API, antrean `extraction`, konkurensi 1). Ia punya akses internet, sedangkan **worker render tetap tanpa internet**, karena isolasi LaTeX tidak boleh dilonggarkan demi ekstraksi.
- `ANTHROPIC_API_KEY` di `.env`; kosong = fitur nonaktif (503 `extraction_disabled`).
- Caddy mengizinkan body hingga 120 MB **khusus** endpoint impor.
- Isi dokumen pedoman dikirim ke Anthropic (disetujui PO). Data mahasiswa **tidak** pernah dikirim.

## 6. Pengujian

| Lapisan | Hasil |
|---|---|
| API | **+10** test, dengan Claude palsu (tanpa jaringan/biaya). Fakta style .docx; DTD ditolak & berkas rusak; verifikasi kutipan memakai PDF template resmi (terverifikasi, halaman dikoreksi 3→5, kutipan karangan `not_found`, toleransi spasi, scan); builder (nilai tidak sah, kunci tak dikenal → isu, konflik Word vs panduan → isu, aturan wajib kosong, struktur dirapikan); bentuk permintaan ke Claude (model, fallback, skema, dokumen PDF, daftar kunci, biaya); stop reason refusal/max_tokens; alur API lengkap (pedoman, sumber, aturan bersumber, isu, template draf yang **tidak bisa diajukan** selama ada aturan kosong); hak akses (mahasiswa & fakultas lain 403); validasi berkas tanpa biaya; fitur nonaktif tanpa key; ekstraksi gagal → ulang |

## 7. Belum dikerjakan

- **Uji akurasi sungguhan** (`scripts/eval_extraction.py`): panduan FMIPA 152 halaman + template resmi dibandingkan dengan kunci jawaban 85 aturan. Perkiraan biaya US$1–2. Menunggu API key dan izin.
- **Pewarisan** antar-pedoman (prodi mewarisi fakultas/universitas) untuk aturan yang tidak disebut pedoman prodi. Saat ini aturan yang tidak ditemukan menjadi kosong.
- UI (R1b).
