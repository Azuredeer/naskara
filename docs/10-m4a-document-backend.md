# Laporan M4a — Model Dokumen (backend)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-04 |
| Lingkup | Migrasi 0006, API dokumen (CRUD, autosave + konflik, revisi, validasi), aset gambar, abstraksi storage |
| Keputusan PO | Storage: abstraksi + disk lokal sekarang, S3/MinIO di M5. Review backend sebelum editor (M4b) |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| Migrasi 0006 | `documents`, `document_revisions` (append-only, C7), `document_assets`, `bib_references`, `document_citations`, `document_template_migrations`; trigger C5 (dokumen hanya mengunci versi template **published**) |
| `uskcore.document` | Validasi dokumen dua lapis + mathguard (dipindahkan dari PoC) |
| Buat dokumen | Dari versi template published, bukan base. Section wajib dibuat otomatis berurutan; bab berjudul terkunci ("PENDAHULUAN" dst.) beserta kerangka subjudul dari template. Metadata (judul, nama, NPM, universitas, fakultas, prodi, tahun) diisi dari profil dan template |
| Autosave (ADR-009) | `PATCH` dengan `base_version`; `UPDATE … WHERE head_version = base` atomik. Kalau kalah cepat → **409** berisi `head_version` dan konten server, agar UI bisa menawarkan pilihan. Judul daftar disinkronkan dari `metadata.title`; versi template dan schema ditentukan server |
| Revisi | Saat dokumen dibuat, manual (dideduplikasi), dan periodik (≥ 10 menit sejak revisi terakhir, saat autosave). Pemulihan menyimpan keadaan sebelumnya sebagai revisi `restore` |
| Validasi | **Simpan** hanya menolak yang merusak integritas atau keamanan. **Kelengkapan** (`GET /validation`) melaporkan section wajib, metadata halaman judul/pengesahan, referensi silang, judul kosong, dan aturan isi pedoman (batas kata abstrak, tingkat judul, titik di akhir judul) |
| Aset gambar | PNG/JPEG saja, maks. 10 MB dan 40 MP. Diverifikasi Pillow, di-**re-encode** (metadata EXIF/teks dibuang, DPI dipertahankan), checksum SHA-256 di `stored_files`. Disajikan hanya untuk pemilik dengan `nosniff`. Soft delete; ditolak bila masih dipakai |
| Storage | Antarmuka `Storage` + `LocalStorage` (anti path traversal, tulis atomik). Docker: volume `storage` |
| Indeks sitasi | `document_citations` dibangun ulang tiap simpan (siap untuk M6) |

## 2. Hasil pengujian

- **API: 94 test lulus**, 20 di antaranya baru untuk dokumen. Topik test baru:
  - akses lintas pemilik (404), termasuk untuk staf template;
  - konflik 409 dengan salinan server;
  - 4 jenis konten berbahaya atau tidak sah ditolak saat simpan;
  - dokumen belum lengkap tetap tersimpan, tapi dilaporkan oleh validasi;
  - revisi periodik dan deduplikasi;
  - pemulihan revisi beserta konflik versinya;
  - trigger append-only dan C5;
  - sanitasi gambar (metadata "Author/GPS" terbukti hilang);
  - penolakan non-gambar, GIF, dan file terlalu besar;
  - siklus hidup aset yang dipakai node figure;
  - indeks sitasi.
- **`packages/core`: 38 test lulus.**
- Migrasi 0006 diuji naik → turun → naik; `alembic check` bersih.

## 3. Perubahan kecil

| Hal | Alasan |
|---|---|
| `document.schema.json`: `heading.content` tidak wajib | Editor menghasilkan judul kosong saat baru dibuat. Judul kosong tetap dilaporkan oleh validasi kelengkapan |
| `revision_reason` + `restore` | Pemulihan revisi harus bisa dibatalkan |
| Dependensi API: Pillow, python-multipart | Sanitasi gambar & upload |

## 4. Batasan

| Hal | Rencana |
|---|---|
| Backend S3/MinIO | M5 (antarmuka sudah siap) |
| Pustaka referensi (CRUD `bib_references`) & sitasi di editor | M6 |
| Migrasi dokumen ke versi template baru (`document_template_migrations`) | Tabel siap; alur pasca-MVP |
| Draft lokal IndexedDB saat offline | Bagian editor (M4b) |
| Tabel tanpa nomor (biodata) | Masih tercatat dari M3; ditangani bersama komponen akademik (M6) |

## 5. Berikutnya (M4b)

Halaman dokumen mahasiswa dan editor Tiptap:
- node sesuai schema (paragraf, judul, list, tabel dengan caption, gambar dengan pemilih aset, page break, kutipan);
- form metadata;
- navigasi per section;
- autosave dengan status dan penanganan konflik;
- riwayat revisi dan panel validasi;
- test e2e.
