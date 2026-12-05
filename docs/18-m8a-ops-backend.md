# Laporan M8a — Rilis & Operasional (backend)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Pemulihan akun (reset via email & oleh admin), wajib ganti password, pembersihan berkala, pemeriksaan konfigurasi produksi |
| Keputusan PO | Aplikasi akan dikomersialkan, jadi reset password dibuat **mandiri via email** (standar layanan komersial) dengan **reset oleh admin** sebagai cadangan. Produksi: 1 VPS + Docker Compose, Caddy, backup harian disimpan 14 hari (M8b) |

## 1. Reset password lewat email

| Endpoint | Perilaku |
|---|---|
| `GET /auth/options` | `{password_reset_email, password_min_length}`, agar halaman login tahu apakah tombol "Lupa password" ditampilkan |
| `POST /auth/password-reset` `{email}` | **Selalu 202 dengan pesan yang sama**, baik email terdaftar atau tidak (tanpa enumerasi akun). Kalau akun ada dan aktif: token acak 256-bit; hanya hash SHA-256 yang disimpan. Token lama pengguna yang belum dipakai dibatalkan. Email dikirim **setelah commit** lewat tugas latar, sehingga waktu respons tidak membocorkan keberadaan akun dan kegagalan SMTP tidak membatalkan apa pun. Batas: 3 per email per jam, 20 per IP per jam |
| `POST /auth/password-reset/confirm` `{token, new_password}` | Token harus berlaku (30 menit), belum dipakai, dan akunnya aktif. Kebijakan password tetap berlaku; password lemah tidak menghabiskan token. Sukses: password diganti, token terpakai, **semua sesi dicabut**, tercatat di audit |

Tautan di email: `{PUBLIC_BASE_URL}/reset-password#token=…`. Token ditaruh di **fragmen URL**, sehingga tidak ikut terkirim ke server web dan tidak tercatat di log akses maupun header Referer.

**Pengirim email** (`app/core/mailer.py`, `MAIL_BACKEND`):
- `smtp`: STARTTLS/SSL dengan login.
- `console`: isi email ditulis ke log, khusus development. Ditolak di produksi karena tautan reset akan bocor ke log.
- `disabled`: reset via email dimatikan dan hanya admin yang bisa mereset.

## 2. Reset oleh admin & wajib ganti password

- `POST /admin/users/{id}/reset-password` (super admin) mengembalikan **password sementara** yang hanya ditampilkan sekali, dengan format mudah dibacakan, mis. `k7mp-q2xa-…` (tanpa 0/O/1/l). Semua sesi pengguna dicabut dan token reset yang masih aktif dibatalkan. Admin tidak bisa mereset dirinya sendiri.
- Kolom baru `users.must_change_password`. Selama bernilai true, semua endpoint selain `auth/me`, `auth/change-password`, dan `auth/logout` membalas `403 password_change_required`. Flag hilang setelah ganti password atau reset via email.
- Ganti password kini menolak password baru yang sama dengan password lama (`password_reused`).

## 3. Pembersihan berkala (`app/modules/ops/cleanup.py`)

Berjalan **setiap jam** lewat Celery beat (`-B` di worker; jadwal disimpan di `/tmp` karena root FS read-only), atau manual dengan `python -m app.cli cleanup`.

| Yang dibersihkan | Aturan |
|---|---|
| PDF pratinjau | `render_outputs.expires_at` lewat (24 jam): baris output, file PDF dan log-nya, serta objek storage. Job tetap ada di riwayat sebagai "PDF tidak tersedia". **Ekspor tidak pernah dihapus** |
| Log compile render gagal | Tidak terhubung ke output dan lebih tua dari 30 hari |
| Sesi | Kedaluwarsa atau dicabut lebih dari 30 hari lalu |
| Token reset | Kedaluwarsa atau terpakai lebih dari 1 hari lalu |

Urutannya: baris DB dihapus lalu di-commit per batch, baru objek storage. Kalau penghapusan storage gagal, yang tersisa hanya objek yatim yang tidak terjangkau pengguna, bukan baris yang menunjuk file hilang. Proses ini idempoten.

## 4. Konfigurasi produksi

Dengan `ENVIRONMENT=production`, **API menolak start** kalau konfigurasinya tidak aman:
- `COOKIE_SECURE` mati;
- `ALLOWED_ORIGINS` masih berisi localhost;
- `PUBLIC_BASE_URL` bukan https;
- password database masih bawaan development;
- storage lokal, atau kunci S3 kosong;
- `MAIL_BACKEND=console`, atau SMTP tanpa host;
- `RENDER_MODE=inline`.

Pemeriksaan yang sama bisa dijalankan sebelum deploy dengan `python -m app.cli check-config` (keluar dengan kode 1 kalau ada masalah).

## 5. Database (migrasi 0009)

- `password_reset_tokens`: id = sha256(token), user_id → users (CASCADE), expires_at, used_at, requested_ip, created_at.
- `users.must_change_password` (boolean, bawaan false).
- Indeks parsial `ix_audit_logs_rate` diperluas dengan `auth.password_reset_requested`.

## 6. Pengujian

| Lapisan | Hasil |
|---|---|
| API | +10 test. Alur reset lengkap (hash tersimpan, password lemah tidak menghabiskan token, sesi lama dicabut, token sekali pakai); email tak terdaftar mendapat jawaban identik tanpa email; token lama batal saat diminta ulang; kedaluwarsa; batas laju; fitur mati tanpa email; password baru harus berbeda; reset oleh admin (sesi dicabut, 403 sampai ganti password, mahasiswa tidak bisa mereset, admin tidak bisa mereset diri sendiri, audit); pemeriksaan konfigurasi produksi; pembersihan (hanya yang kedaluwarsa, ekspor & pratinjau segar aman, objek storage terhapus, job tetap ada, idempoten) |

## 7. Berikutnya (M8b)

- Halaman **Lupa password** dan **Atur password baru**, halaman wajib ganti password, dan tombol **Reset password** di Admin → Pengguna.
- `docker-compose.prod.yml` + Caddy (HTTPS otomatis, header keamanan), tanpa port internal yang terbuka.
- Backup harian (pg_dump + salinan object storage), disimpan 14 hari, dengan skrip restore yang diuji.
- Panduan deploy & operasional.
