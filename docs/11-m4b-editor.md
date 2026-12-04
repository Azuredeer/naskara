# Laporan M4b — Editor Dokumen

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-04 |
| Lingkup | Daftar dokumen, editor Tiptap per section, data dokumen, autosave + konflik + cadangan lokal, revisi, kelengkapan, e2e |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| Dashboard | "Dokumen saya" + **Dokumen baru** (memilih template yang sudah terbit; dokumen terkunci pada versi itu) |
| Navigasi | Daftar bagian mengikuti struktur template: halaman otomatis (Halaman Judul, Daftar Isi, Daftar Pustaka, …) ditampilkan sebagai keterangan; bagian yang ditulis dapat dibuka; bagian opsional/berulang (Deklarasi, Daftar Istilah, Lampiran) bisa ditambah dan dihapus |
| Editor | Tiptap dibatasi pada node schema. Toolbar: paragraf / subjudul (tingkat dibatasi aturan `heading.max_level` template; FMIPA = 2), tebal/miring/garis bawah/super/subskrip, daftar berbutir & bernomor, kutipan panjang, **tabel berjudul** (judul wajib, catatan sumber, baris judul kolom), **gambar** (unggah atau pilih aset, judul wajib, lebar), halaman baru, undo/redo. Judul bab yang dikunci template tidak dapat diubah |
| Data dokumen | Judul (ID/EN), penulis, NPM, institusi, tanggal, pembimbing (maks. 5, dengan NIP), koordinator prodi, dekan, kata kunci. Field yang diwajibkan template diberi tanda * |
| Autosave | Debounce 2 detik; status *Belum disimpan / Menyimpan / Tersimpan / Gagal, mencoba lagi*; retry backoff sampai 30 detik; peringatan saat menutup tab |
| Konflik | 409 → dialog: **Muat versi tersimpan** atau **Pakai versi saya**. Pilihan kedua mencatat versi server ke riwayat revisi sebelum menimpanya |
| Cadangan lokal | Setiap perubahan disimpan ke IndexedDB. Saat dokumen dibuka dan ada perubahan yang belum sampai server, editor menawarkan **Pulihkan / Buang** |
| Riwayat | Simpan revisi manual; pulihkan revisi (keadaan sebelumnya tercatat sebagai "Sebelum pemulihan") |
| Kelengkapan | Panel memeriksa kelengkapan terhadap template, dengan pesan untuk mahasiswa (mis. "Nama dekan belum diisi (dipakai di Halaman Pengesahan) — lengkapi di Data dokumen") |

## 2. Keputusan teknis

- **Converter murni Tiptap ⇄ schema** (`convert.ts`). Nama node Tiptap (camelCase) tidak dipaksakan ke schema. Node dan mark di luar allowlist dibuang, sehingga tempelan dari Word tidak membawa format liar. Blok tanpa id atau dengan id duplikat diberi id baru.
- **Node M6 tidak hilang.** Persamaan, sitasi, referensi silang, dan catatan kaki ditampilkan read-only dan disimpan utuh. Converter terbukti bolak-balik tanpa kehilangan data pada fixture FMIPA yang memuat semua jenis node.
- **Judul tabel/gambar kosong ditahan di klien.** Autosave tidak mengirim dokumen yang pasti ditolak schema, dan status memberi tahu yang harus diisi.
- **Dialog modal ditutup saat halaman disembunyikan.** Next.js 16 menyimpan halaman sebelumnya secara tersembunyi (React Activity). Tanpa perbaikan ini, dialog "Dokumen baru" yang tetap terbuka membuat editor tidak dapat diklik. Ditemukan lewat e2e.

## 3. Pengujian

| Lapisan | Hasil |
|---|---|
| Unit (Vitest) | **7 test** converter: bolak-balik fixture, idempoten, nama node, buang node/mark asing, id baru/duplikat, header tabel & rowspan, deteksi judul kosong |
| E2E (Playwright) | **12 skenario lulus** (6 admin dari M3b + 6 editor baru) |
| API / core | 94 / 38 test (tidak berubah, kecuali label halaman di pesan kelengkapan) |

Skenario e2e editor:
1. Membuat dokumen dari template terbit; mengetik di Bab I → "Tersimpan" → dimuat ulang → teks tetap ada.
2. Menyisipkan tabel berjudul dan gambar (unggah PNG). Judul gambar dikosongkan → tidak dikirim, pengguna diberi tahu; diisi lagi → tersimpan.
3. Panel kelengkapan menunjukkan "Nama dekan belum diisi"; setelah diisi di Data dokumen, pesan hilang.
4. Dua tab: tab B menyimpan lebih dulu → tab A mendapat dialog konflik → memuat versi tersimpan.
5. Simpan revisi → menulis teks → pulihkan → teks hilang dan revisi "Sebelum pemulihan" tercatat.
6. Jaringan ke server diputus → status "mencoba lagi" → halaman dibuka ulang → tawaran pemulihan dari perangkat → teks kembali dan tersimpan.

## 4. Batasan

| Hal | Rencana |
|---|---|
| Persamaan, sitasi & pustaka, referensi silang, catatan kaki (edit) | M6 |
| Penomoran bab/tabel/gambar tampil di editor | M6 (dihitung renderer; temuan PoC #4) |
| Penggabungan sel tabel | Tidak disediakan (schema 1.0 belum mendukung rowspan) |
| Pratinjau PDF | M5 |
| Satu editor per section | Pencarian lintas bab belum ada |
