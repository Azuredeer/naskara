# Laporan M6b — Komponen Akademik di Editor

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Persamaan, sitasi & pustaka referensi, referensi silang, catatan kaki, tabel tanpa nomor, nomor tampil di editor |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| Persamaan | Tombol **∑ Persamaan** → input LaTeX dengan **pratinjau KaTeX langsung** dan **validasi ke server** (allowlist renderer; mis. `\input` ditolak dan tombol Selesai dinonaktifkan). Tampil rata kiri/menjorok sesuai `equation.alignment`/`equation.indent` template, dengan nomor (2.1). Opsi "bernomor" dikunci bila pedoman mewajibkan (`equation.numbering_required`). KaTeX dengan `trust: false` |
| Sitasi | Tombol **❞ Sitasi** → pilih satu/lebih referensi, bentuk **dalam kurung** atau **naratif**, halaman/lokasi, dengan pratinjau. Referensi baru dapat ditambah langsung dari dialog. Chip di teks menampilkan pratinjau APA yang mengikuti aturan template (FMIPA: "Kim and Lee (2002)", "et al."); klik untuk mengubah |
| Pustaka referensi | Halaman `/references` dari dashboard: daftar, cari, tambah, ubah, hapus (ditolak bila masih dikutip, dengan pesan) |
| Referensi silang | Tombol **↗ Ref. silang** → pilih tabel/gambar/persamaan/subbab dari daftar bernomor; chip "Tabel 2.1" diperbarui otomatis bila urutan berubah; target yang hilang ditandai merah |
| Catatan kaki | Tombol **¹ Catatan kaki** → isi teks; penanda * di teks, klik untuk mengubah |
| Tabel tanpa nomor | Kotak centang **Tanpa nomor (biodata)** di panel tabel; judul tidak diperlukan |
| Nomor di editor | Label bab ("BAB II") di atas judul, nomor subjudul (1.1), "Tabel 2.1. …", "Gambar 2.1.", persamaan (2.1). Dihitung server (`uskcore.numbering`, sama dengan PDF) dan diperbarui setiap kali tersimpan |

## 2. Pengujian

| Lapisan | Hasil |
|---|---|
| Unit (Vitest) | 12 test (+5: pratinjau sitasi FMIPA/Indonesia, beberapa referensi & lokator, referensi hilang; tabel tanpa nomor di converter) |
| E2E (Playwright) | **18 skenario lulus** (termasuk render PDF sungguhan dengan `E2E_RENDER=1`) |

Skenario baru: persamaan berbahaya ditolak → persamaan sah dirender KaTeX dan bernomor (2.1) → referensi ditambah dari dialog, pratinjau "(Kim and Lee, 2002)" / "Kim and Lee (2002)" → tabel menjadi "Tabel 2.1. Data uji" → referensi silang "Tabel 2.1" → catatan kaki → semuanya tetap ada setelah halaman dimuat ulang; tabel tanpa nomor di Biodata; referensi yang dikutip tidak dapat dihapus dari pustaka.

File spec e2e kini diberi awalan nomor (`01-admin` … `04-academic`) karena urutannya penting.

## 3. Catatan & batasan

| Hal | Keterangan |
|---|---|
| Nomor diperbarui setelah tersimpan | Objek baru menampilkan "…" sampai autosave selesai (±2 detik) |
| Catatan kaki | Isi teks biasa (sitasi di dalam catatan kaki belum dapat dibuat lewat UI) |
| Impor referensi (BibTeX/DOI otomatis) | Belum; DOI lookup butuh layanan eksternal — diputuskan kemudian |
| Pratinjau sitasi | Perkiraan APA untuk penulis; format final dari biblatex-apa di PDF |
