# Laporan M8b — Rilis & Operasional (UI & deploy)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Halaman pemulihan akun, reset oleh admin di UI, konfigurasi produksi (Caddy), backup/restore, panduan deploy |

## 1. UI akun

| Halaman / bagian | Isi |
|---|---|
| Login | Tautan **Lupa password?** |
| `/forgot-password` | Form email → pesan netral "Bila email tersebut terdaftar…". Kalau email belum dikonfigurasi (`MAIL_BACKEND=disabled`), halaman meminta pengguna menghubungi admin |
| `/reset-password#token=…` | Token dibaca dari fragmen lalu **langsung dihapus dari address bar**. Password baru + konfirmasi (dicek di klien), pesan jelas saat token kedaluwarsa/terpakai dengan tautan "Minta tautan baru". Halaman `no-referrer` dan `noindex` |
| `/change-password` | Untuk semua pengguna (nama di header kini menjadi tautan ke sini). Setelah reset oleh admin: pesan "Admin telah mereset password Anda", label "Password sementara", dan semua halaman lain dialihkan ke sini (di server lewat `requireMe`, di klien lewat respons `password_change_required`) |
| Admin → Pengguna & peran | Tombol **Reset password** (konfirmasi dulu), lalu dialog password sementara (tampil sekali, tombol Salin, pengingat memberikannya lewat saluran pribadi). Badge **Menunggu ganti password**. Tidak tersedia untuk akun sendiri |

Backend email baru `file` (`MAIL_FILE_DIR`): tiap email ditulis sebagai `.eml`. Dipakai untuk development dan e2e (membaca tautan reset), dan ditolak di produksi.

## 2. Produksi (`deploy/`)

| Berkas | Isi |
|---|---|
| `docker-compose.prod.yml` | Caddy, web, api (2 proses), worker, PostgreSQL, Redis (tanpa persistensi; status job di DB), SeaweedFS, backup. Hanya Caddy yang membuka port; layanan data dan worker ada di jaringan internal tanpa internet. Healthcheck, `restart: unless-stopped`, rotasi log |
| `Caddyfile` | HTTPS otomatis, `/api/*` langsung ke FastAPI, HSTS, nosniff, Referrer-Policy, Permissions-Policy, CSP `frame-ancestors 'self'`, batas body 30 MB, zstd/gzip, log JSON |
| `scripts/init.sh` | Membuat `.env` dengan kredensial acak (DB, S3) serta `secrets/s3.json` dan `secrets/rclone.conf` (mode 600). Aman diulang |
| `scripts/deploy.sh` | Tolak nilai contoh → build → `check-config` → backup sebelum migrasi (kalau sudah berjalan) → migrasi → jalankan |
| `backup/` | Image `postgres:16-alpine` + rclone. Jadwal crond (bawaan 02:30 WIB): `pg_dump -Fc` + salinan bucket + `MANIFEST` (sha256), ditulis atomik, retensi 14 hari, salinan opsional ke remote di luar VPS. `restore.sh` memverifikasi sha256, meminta konfirmasi, menjalankan `pg_restore --clean --single-transaction`, lalu `rclone sync` bucket |
| `docs/19-deploy.md` | Panduan: kebutuhan server, instalasi pertama, pengaman, pembaruan, backup & pemulihan, pemantauan, masalah umum |

## 3. Bug yang ditemukan

- **ECONNRESET intermiten antara proxy dan API.** uvicorn menutup koneksi keep-alive menganggur setelah 5 detik, sedangkan proxy di depannya (Next di dev, Caddy di produksi) menyimpannya lebih lama. Request yang terkirim tepat saat uvicorn menutup koneksi akan ter-reset ("Server tidak merespons."). Ini menjelaskan gejala sesekali sejak M4b dan kegagalan e2e "konflik dua tab". Perbaikannya: uvicorn `--timeout-keep-alive 65`, Caddy `keepalive 30s` ke API dan `4s` ke Next (Node menutup setelah 5 detik). Pihak klien kini selalu menutup lebih dulu.
- E2E: Next.js menyimpan halaman sebelumnya secara tersembunyi (Activity) dan punya elemen `role="alert"` sendiri (route announcer), sehingga locator tes dibuat spesifik.

## 4. Pengujian

| Lapisan | Hasil |
|---|---|
| API | 131 test (+1: backend email `file`) |
| E2E | **22 lulus**, 1 dilewati (render PDF penuh, butuh `E2E_RENDER=1`). Baru: `06-account.spec.ts`. (1) Lupa password lewat email `.eml` → tautan → password baru: konfirmasi tidak cocok ditolak, token sekali pakai, password lama ditolak. (2) Reset oleh admin → login dengan password sementara → semua halaman dialihkan ke ganti password → lanjut bekerja. "Konflik dua tab", yang sebelumnya gagal karena ECONNRESET, kini lulus |
| Konfigurasi | `docker compose config` produksi valid; `caddy validate` valid |
| **Backup → restore (Docker, data nyata)** | Backup dari Postgres + SeaweedFS dev (4 pengguna, 3 dokumen, 113 audit log, 8 objek termasuk PDF render). Restore ke DB & bucket **terpisah**: jumlah baris 7 tabel dan versi migrasi identik; `rclone check` 8 objek cocok, 0 beda. Restore kedua ke DB yang sudah berisi (`--clean`) berhasil. Trigger append-only `audit_logs` ikut pulih dan tetap menolak DELETE. Dump rusak ditolak (sha256 ≠ MANIFEST). Retensi 14 hari: backup 34 hari dihapus, 10 hari dipertahankan. Penjadwal: crontab benar dan password berisi `' $ "` serta spasi terbaca persis |

## 5. Temuan tambahan saat verifikasi

- Membuka tautan reset kedua kali di **tab yang sama** tidak memuat ulang halaman karena hanya fragmen `#token` yang berubah, sehingga form tetap menampilkan "berhasil". Form kini mendengarkan `hashchange` dan membaca ulang token.
- Satu putaran e2e dihentikan sistem karena memori komputer hampir habis. Dua server uji (uvicorn & next) tertinggal sebagai proses yatim dan sudah dihentikan. Verifikasi diulang satu per satu.
