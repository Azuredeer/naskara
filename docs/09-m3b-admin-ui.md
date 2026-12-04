# Laporan M3b — UI Admin Template Management

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-04 |
| Lingkup | Halaman admin web untuk pedoman, template, organisasi, dan peran; test end-to-end Playwright |

## 1. Halaman

| Halaman | Pengguna | Isi |
|---|---|---|
| Pedoman (daftar) | admin/approver template | Pedoman dalam scope, jumlah aturan per status, isu yang belum selesai |
| Pedoman (detail) → Aturan | admin/approver | Tabel 85 aturan: nilai, halaman & kutipan sumber, catatan keputusan, status + siapa yang memverifikasi. Filter status/kelompok/teks. Approver: Verifikasi, Setujui, Tolak (wajib alasan), serta **setujui/verifikasi massal** dengan konfirmasi. Admin: ubah aturan (peringatan bila status verifikasi akan direset), tambah aturan |
| Pedoman (detail) → Isu & konflik | admin/approver | K1–K13 dengan usulan dan keputusan; catat isu baru; putuskan (sementara/selesai) |
| Pedoman (detail) → Info | admin | Metadata pedoman (judul, penerbit, SK, tanggal, status) |
| Template (daftar) | admin/approver | Template dan versinya; impor JSON (`template.schema.json`); versi baru dari versi mana pun |
| Versi template | admin/approver | Status dan jejak (pembuat, waktu ajukan, penerbit, hash); **panel pemeriksaan** (dapat dirender / syarat terbit); tab Aturan (nilai + sumber, tautkan ke aturan pedoman), Struktur (daftar section, edit JSON), Induk (pewarisan dari base published), Riwayat review. Tombol alur kerja sesuai status, peran, dan aturan pembuat ≠ reviewer. Unduh snapshot JSON |
| Organisasi | super admin | Pohon universitas → fakultas → departemen → prodi; tambah entri |
| Pengguna & peran | super admin | Cari pengguna, beri/cabut peran berscope |

Tambahan kecil di API: `GET /api/v1/templates/rule-registry` (dipakai editor nilai) dan `GET /api/v1/admin/people?ids=` (nama verifikator/reviewer, khusus staf).

## 2. Prinsip UI

- **Nilai template tidak diketik bebas.** Di versi template, admin memilih aturan pedoman yang akan ditautkan; nilainya ikut aturan tersebut. Untuk mengoreksi nilai, admin diarahkan ke halaman pedoman.
- **Tombol mengikuti wewenang.** Wewenang dihitung dari peran dan hierarki scope (sama dengan API). API tetap memutuskan; tombol hanya disembunyikan agar tidak membingungkan.
- **Tindakan permanen dikonfirmasi:** terbit, arsip, hapus draft, dan persetujuan massal.

## 3. Pengujian

| Lapisan | Hasil |
|---|---|
| API | **74 test lulus** (2 test baru untuk endpoint di atas) |
| Web | Lint, typecheck, dan `next build` lulus |
| **End-to-end (Playwright, Chromium)** | **6 skenario lulus** terhadap API + web + PostgreSQL sungguhan |

Skenario e2e:
1. Mahasiswa tidak melihat menu Admin dan dialihkan bila membuka `/admin`.
2. Admin melihat pedoman FMIPA (85 aturan Diekstrak, isu K13); tidak ada tombol Setujui untuk admin.
3. Approver memverifikasi `page.margin_left` (3,5 cm; tercatat "oleh Approver Template"), lalu menyetujui semua 85 aturan sekaligus.
4. Admin mengajukan template (panel menunjukkan "Siap terbit"); approver menyetujui dan menerbitkan; halaman menampilkan status Terbit, hash, dan pesan "isinya beku".
5. Versi terbit tidak punya tombol Ubah; "Versi baru" membuat draft v0.2.0 yang dapat diubah.
6. Super admin menambah prodi dan memberi peran Reviewer ke mahasiswa.

Job `e2e` juga ditambahkan ke GitHub Actions.

## 4. Catatan

| Hal | Keterangan |
|---|---|
| Struktur template diedit sebagai JSON | Cukup untuk admin teknis saat pilot; editor visual struktur bisa menyusul bila dibutuhkan |
| Audit log belum ditampilkan di web | Tersedia di API (`/api/v1/admin/audit-logs`) |
| Upload PDF pedoman & logo | Menunggu object storage (M5) |
| Tampilan mobile | Dioptimalkan untuk desktop (pengguna admin) |
