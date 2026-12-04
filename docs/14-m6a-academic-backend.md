# Laporan M6a — Komponen Akademik (backend)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Pustaka referensi, penomoran untuk editor, tabel tanpa nomor, validasi persamaan langsung, perbaikan halaman judul |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| Pustaka referensi (`/api/v1/references`) | CRUD milik pengguna (artikel, buku, prosiding, tesis, daring, laporan). Divalidasi terhadap `reference.schema.json` (pola halaman, DOI, URL `http(s)` saja, penulis wajib nama keluarga/organisasi). DOI dinormalkan (`https://doi.org/…` → `10.…`) dan unik per pengguna. Pencarian judul/penulis/tahun. **Tidak dapat dihapus selama masih dikutip**; `…/usage` menunjukkan dokumen yang mengutip |
| Penomoran (`uskcore.numbering`) | Nomor yang akan dicetak: BAB I…, subjudul 1.1 (sampai `heading.numbering_depth`), Tabel/Gambar/persamaan per bab (2.1) atau berurutan sesuai `numbering.float_scope`, Lampiran 1 (atau A). Endpoint `GET /documents/{id}/numbering` untuk editor dan pemilih referensi silang |
| Tabel tanpa nomor | `table.attrs.numbered = false`: judul boleh kosong, tidak masuk Daftar Tabel, tidak menaikkan nomor tabel berikutnya, tidak dapat dirujuk. Dipakai untuk biodata/rincian biaya (batasan sejak M3) |
| Validasi persamaan | `POST /math/check`: allowlist yang sama dengan renderer, untuk umpan balik saat mengetik |
| Halaman judul & pengesahan | Baris yang dipusatkan (mis. "Diajukan untuk melengkapi …") kini benar-benar di tengah: indentasi paragraf pertama dinolkan dan `\newline` memakai pemisah baris milik `center` |

## 2. Pengujian

| Lapisan | Hasil |
|---|---|
| `uskcore` | +5 test penomoran (romawi/alfabet, FMIPA, berurutan, tabel tanpa nomor, referensi silang ke tabel tanpa nomor ditolak) |
| Renderer (TeX Live) | Test baru membandingkan **setiap nomor dari `uskcore.numbering` dengan teks PDF hasil render** (tabel, gambar, persamaan), memastikan tabel tanpa nomor tercetak tanpa menggeser nomor, dan dua baris tujuan di halaman judul berpusat sama (selisih < 2 pt) |
| API | +9 test: CRUD & normalisasi DOI, 4 jenis data tidak valid, privasi antarpengguna, referensi yang dikutip tidak dapat dihapus, penomoran dokumen, cek persamaan |
| PoC | Snapshot `.tex` diperbarui (perubahan layout pack bersama) |

## 3. Temuan

- `longtable` menaikkan counter tabel walau tanpa `\caption`, sehingga tabel bernomor sesudah tabel tanpa nomor bergeser (3.1 → 3.2). Ditemukan oleh test pembanding nomor; diperbaiki di layout pack.
- Baris pertama teks yang dipusatkan bergeser ±33 pt karena `\newline` di dalam `center`; diukur dari posisi teks PDF.

## 4. Berikutnya (M6b, UI)

Persamaan (input + pratinjau KaTeX + validasi langsung), pustaka referensi & sisip sitasi APA, referensi silang dengan pemilih target bernomor, catatan kaki, tabel tanpa nomor, dan nomor tampil di editor.
