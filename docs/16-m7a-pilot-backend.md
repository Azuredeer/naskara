# Laporan M7a — Validasi & Pilot (backend)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Kalibrasi spasi (K11) terhadap template resmi, lokasi masalah untuk penyorotan di editor, pembatasan laju login/daftar, umpan balik dalam aplikasi, statistik pilot |
| Keputusan PO | Acuan kalibrasi = `template/template TA 2024.pdf` (resmi). Pendaftaran **tidak dibatasi domain USK** karena produk akan dipakai kampus lain di Aceh dan Indonesia. Akses pembimbing ditunda |

## 1. Kalibrasi spasi (K11)

Jarak antarbaseline diukur dari PDF template resmi dan dari PDF hasil render dokumen contoh (teks 12 pt):

| Bagian | Template resmi | Hasil render | Selisih |
|---|---|---|---|
| Isi 1,5 spasi (Kata Pengantar, hlm. 7 template / Bab I hasil render) | 20,7 pt | 20,6–20,7 pt | < 0,1 pt |
| Spasi tunggal (Abstrak, hlm. 5–6 template) | 13,8 pt | 13,7–13,8 pt | < 0,1 pt |

Artinya "1 spasi" Word untuk Times New Roman = **1,15 em**, sama dengan nilai `calibration.single_line_em` di layout pack. **K11 selesai** tanpa mengubah nilai. Hasil ini dikunci oleh test renderer `test_line_spacing_calibrated_to_official_template`.

**Temuan untuk diputuskan (K14):** teks di halaman template mulai di x = 113,4 pt (4 cm), sedangkan pedoman hlm. 50 menulis "Margin kiri = 3,50 cm". Halaman "template TA 2024.pdf" adalah lampiran Panduan dan tercetak dengan margin dokumen Panduan sendiri, jadi aturan tertulis (3,5 cm) tetap dipakai. Koordinator TA perlu memastikan nilainya saat memverifikasi aturan `page.margin_left`.

## 2. Lokasi masalah (untuk penyorotan di editor)

- `ValidationReport` di `uskcore` kini punya `issues`: `{severity, message, section_id, node_id}`, berisi semua error dan peringatan beserta lokasinya. Contohnya judul kosong, judul diakhiri titik, persamaan tidak valid atau tidak bernomor, section kosong, dan referensi silang yang hilang. `errors` dan `warnings` (teks) tetap ada untuk kompatibilitas.
- `GET /documents/{id}/validation` mengembalikan `issues`.
- Kegagalan compile LaTeX sudah membawa `error_node_id` sejak M5a: penanda `% node:<id>` di `.tex` dicocokkan dengan nomor baris di log.

## 3. Pembatasan laju

Dihitung dari `audit_logs`, karena kejadiannya memang sudah diaudit. Dengan begitu batasnya berlaku lintas instance API, tidak bergantung pada Redis, dan tetap terekam sebagai jejak audit. Indeks parsial `ix_audit_logs_rate` membuat kuerinya murah.

| Kejadian | Batas bawaan | Pengaturan |
|---|---|---|
| Login gagal per email | 5 per 15 menit; selama terkunci, password yang benar pun ditolak | `LOGIN_MAX_FAILURES_PER_EMAIL`, `RATE_LIMIT_WINDOW_MINUTES` |
| Login gagal per IP | 30 per 15 menit | `LOGIN_MAX_FAILURES_PER_IP` |
| Pendaftaran per IP | 10 per jam | `REGISTER_MAX_PER_IP_PER_HOUR` |
| Umpan balik per pengguna | 20 per jam | `FEEDBACK_MAX_PER_USER_PER_HOUR` |

Saat batas tercapai, API membalas `429 rate_limited` dengan header `Retry-After` dan pesan "Coba lagi dalam N menit". Nilai `0` menonaktifkan batas; e2e memakai `REGISTER_MAX_PER_IP_PER_HOUR=0` karena semua akun uji berasal dari 127.0.0.1. IP diambil dari `request.client`, jadi di balik reverse proxy uvicorn harus dijalankan dengan `--proxy-headers` (catatan M8).

## 4. Umpan balik (`feedback`, migrasi 0008)

| Endpoint | Siapa | Isi |
|---|---|---|
| `POST /feedback` | pengguna login | Kategori `bug` / `suggestion` / `question`, pesan (1–4000 karakter), halaman, dan opsional dokumen serta job render. Dokumen hanya ditautkan bila milik pengirim; id asing diabaikan tanpa error agar tidak membocorkan keberadaannya. Konteks yang disimpan: user agent dan status/error job render terkait |
| `GET /admin/feedback?status=` | super admin | Daftar terbaru dengan nama dan email pengirim, judul dokumen, dan penangan |
| `PATCH /admin/feedback/{id}` | super admin | Status `new` → `in_progress` → `resolved` / `dismissed`, catatan admin; tercatat di audit |

## 5. Statistik pilot (`GET /admin/stats?days=1..90`)

Hanya angka agregat, tanpa isi dokumen:
- **Pengguna:** total, baru, aktif (login dalam periode).
- **Dokumen:** total, baru, aktif (tersimpan dalam periode).
- **Render:** total, berhasil, gagal, antre, tingkat kegagalan, rata-rata dan p95 durasi, cache hit, kegagalan per kode error.
- **Umpan balik:** terbuka, baru, per kategori.
- **Seri harian:** zona WIB; hari tanpa kejadian diisi nol.

Hanya super admin. Statistik per universitas/fakultas untuk admin berscope menyusul bila pilot meluas ke kampus lain.

## 6. Pengujian

| Lapisan | Hasil |
|---|---|
| API | 110 → **119** test. Termasuk: kunci login setelah 5 kegagalan (password benar ditolak, `Retry-After`), kunci per email, jendela waktu, batas per IP & pendaftaran, alur umpan balik (kirim, mahasiswa ditolak membaca, admin mengubah status, audit), validasi & dokumen asing, batas umpan balik, bentuk statistik, `issues` di endpoint validasi |
| `uskcore` | +1 test: `issues` membawa `section_id`/`node_id` dan jumlahnya = errors + warnings |
| Renderer (TeX Live) | +1 test kalibrasi K11 terhadap nilai template resmi |

## 7. Berikutnya (M7b)

- Editor: klik masalah di panel Kelengkapan atau error render → pindah ke section-nya, gulir ke node, dan sorot.
- Tombol **Umpan balik** di header (konteks dokumen/job render terisi otomatis).
- Halaman admin **Umpan balik** dan **Dasbor pilot**.
- Pesan 429 yang ramah di halaman login/daftar.
