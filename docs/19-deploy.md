# Panduan Deploy & Operasional (produksi)

Target: **satu VPS Linux + Docker Compose**, HTTPS otomatis oleh Caddy, backup harian disimpan 14 hari. Semua berkas ada di `deploy/`.

```
Internet ──443/80──▶ Caddy ──/api/*──▶ api (FastAPI, 2 proses) ──┐
                       └────────────▶ web (Next.js) ──────────────┤
                                                                   ▼  jaringan internal (tanpa internet)
                         worker (TeX Live, Celery + jadwal) ◀──▶ PostgreSQL · Redis · SeaweedFS (S3)
                         backup (pg_dump + salinan bucket, harian)
```

## 1. Kebutuhan

| Komponen | Minimum pilot | Catatan |
|---|---|---|
| CPU / RAM | 4 vCPU / 8 GB | Render LaTeX dibatasi 2 CPU / 2 GB per worker; build image butuh sekitar 4 GB saat build |
| Disk | 80 GB SSD | Image TeX Live sekitar 5 GB, data, dan backup 14 hari (sekitar 14 × ukuran data) |
| OS | Ubuntu 24.04 LTS / Debian 12 | Docker Engine 27+ dengan plugin `docker compose` |
| Jaringan | IP publik; port 22, 80, 443 | DNS `A`/`AAAA` domain menunjuk ke IP server **sebelum** start pertama |
| Email | Akun SMTP (host, port, user, password, alamat pengirim) | Untuk reset password. Atur SPF/DKIM domain pengirim agar email tidak masuk spam |

## 2. Instalasi pertama

```bash
# di server, sebagai user dengan akses docker
sudo ufw allow 22,80,443/tcp && sudo ufw allow 443/udp && sudo ufw enable
git clone <repo> usk-writer && cd usk-writer/deploy
./scripts/init.sh                 # membuat .env + kredensial acak (DB, S3) dan secrets/
nano .env                         # isi DOMAIN, ACME_EMAIL, MAIL_FROM, SMTP_*
./scripts/deploy.sh               # build → cek konfigurasi → migrasi → jalankan
```

Lalu buat data awal (sekali):

```bash
alias dcp='docker compose -f docker-compose.prod.yml --env-file .env'
dcp run --rm api python -m app.cli seed-org              # USK, fakultas, prodi, jenis dokumen
dcp run --rm api python -m app.cli seed-fmipa            # pedoman + template draft FMIPA (bila dipakai)
dcp run --rm api python -m app.cli seed-assets           # logo USK
dcp run --rm -it api python -m app.cli create-superadmin --email admin@domain --name "Nama Admin"
```

Buka `https://DOMAIN`. Sertifikat diterbitkan otomatis dalam beberapa detik; kalau gagal, lihat `dcp logs caddy` (biasanya DNS belum mengarah ke server atau port 80 tertutup).

**Belum punya SMTP?** Isi `MAIL_BACKEND=disabled`. Tombol "Lupa password" akan meminta pengguna menghubungi admin, dan admin mereset lewat Admin → Pengguna & peran → **Reset password**.

**Masuk dengan Google (opsional).** Di Google Cloud Console buat OAuth client jenis *Web application* dengan Authorized redirect URI `https://<DOMAIN>/api/v1/auth/google/callback`. Lalu isi `GOOGLE_CLIENT_ID` dan `GOOGLE_CLIENT_SECRET` di `.env` dan jalankan ulang `api`. Bila kosong, tombol Google tidak tampil. Pengguna Google tetap dibatasi `ALLOWED_EMAIL_DOMAINS` bila diisi.

## 3. Pengaman yang aktif

| Pengaman | Di mana |
|---|---|
| API menolak start bila konfigurasi tidak aman (cookie tanpa HTTPS, origin localhost, password DB bawaan, storage lokal, email ke log, dll.) | `app.cli check-config`; dijalankan juga oleh `deploy.sh` |
| Hanya Caddy membuka port; DB, Redis, S3, dan worker ada di jaringan internal tanpa internet | `docker-compose.prod.yml` |
| HSTS, nosniff, Referrer-Policy, Permissions-Policy, CSP `frame-ancestors 'self'`, batas body 30 MB | `Caddyfile` |
| IP klien asli untuk audit & pembatasan laju (Caddy menimpa `X-Forwarded-For` dari internet) | `Caddyfile` + `FORWARDED_ALLOW_IPS` |
| Worker render: root FS read-only, `cap_drop: ALL`, `no-new-privileges`, batas PID/memori/CPU, `-no-shell-escape` | `docker-compose.prod.yml`, `uskrender` |
| Per proses LaTeX/biber: lingkungan bersih (rahasia worker tidak diteruskan), batas memori (`RENDER_MEMORY_MB`, bawaan 1 GB) / CPU / ukuran berkas / tanpa core dump, seluruh grup proses dimatikan saat waktu habis | `uskrender/compiler.py` (docs/24) |
| Log container dirotasi (10 MB × 5) | `x-logging` |
| Pembersihan per jam: PDF pratinjau > 24 jam, log render gagal > 30 hari, sesi & token lama | Celery beat di worker |

## 4. Pembaruan aplikasi

```bash
cd usk-writer && git pull
./deploy/scripts/deploy.sh        # backup otomatis sebelum migrasi bila aplikasi sedang berjalan
```

Migrasi database hanya maju. Untuk kembali ke versi sebelumnya setelah migrasi: `git checkout <tag-lama>`, pulihkan backup yang dibuat `deploy.sh` sebelum migrasi (§5), lalu jalankan `deploy.sh`.

## 5. Backup & pemulihan

Backup berjalan otomatis setiap hari pukul **02:30 WIB** (`BACKUP_SCHEDULE`, zona UTC) ke `deploy/backups/<timestamp>/`:

| Berkas | Isi |
|---|---|
| `db.dump` | `pg_dump` format custom |
| `storage/` | salinan seluruh objek bucket (PDF ekspor, gambar, logo, PDF pedoman) |
| `MANIFEST` | waktu, sha256 & ukuran `db.dump`, jumlah objek |

Backup yang lebih tua dari `BACKUP_RETENTION_DAYS` (14) dihapus otomatis. Folder hanya muncul setelah backup **lengkap** (ditulis ke `.in-progress-…` lalu dipindah atomik).

**Salinan di luar server (disarankan).** Backup di disk VPS yang sama tidak melindungi dari kehilangan server. Tambahkan remote rclone (S3/Backblaze/Google Drive, dll.) ke `deploy/secrets/rclone.conf`, lalu isi `BACKUP_REMOTE=nama-remote:folder`.

```bash
dcp run --rm backup backup.sh                       # backup manual sekarang
ls deploy/backups                                   # daftar backup

# pemulihan (MENIMPA data saat ini)
dcp stop web api worker
dcp run --rm backup restore.sh 20261205T193000Z     # verifikasi sha256, minta konfirmasi "pulihkan"
dcp up -d
```

`restore.sh` memeriksa sha256 `db.dump` terhadap `MANIFEST`, memulihkan database dalam satu transaksi (`pg_restore --clean --single-transaction`), lalu menyamakan bucket dengan salinan backup. **Uji pemulihan secara berkala** (mis. bulanan) di server lain atau di salinan staging.

## 6. Pemantauan harian

| Apa | Perintah / tempat |
|---|---|
| Status layanan & healthcheck | `dcp ps` (kolom STATUS harus `healthy`) |
| Log | `dcp logs -f --tail=100 api worker caddy` |
| Kesehatan API | `curl https://DOMAIN/api/health` |
| Penggunaan & render gagal | Admin → **Dasbor pilot** |
| Laporan pengguna | Admin → **Umpan balik** |
| Backup terakhir | `ls -lt deploy/backups | head` dan log `dcp logs backup` |
| Disk | `df -h` dan `docker system df`; bersihkan image lama: `docker image prune` |

## 7. Masalah umum

| Gejala | Penyebab & tindakan |
|---|---|
| `deploy.sh` berhenti di "periksa konfigurasi produksi" | Baca daftar masalahnya; perbaiki `.env` |
| Sertifikat tidak terbit | DNS belum mengarah ke server, atau port 80/443 tertutup. `dcp logs caddy` |
| Render selalu `RENDER_TIMEOUT` / lambat | CPU penuh; cek `docker stats`. Naikkan `cpus`/`mem_limit` worker atau ukuran VPS |
| Email reset tidak sampai | `dcp logs api | grep "gagal mengirim email"`; periksa SMTP_*, SPF/DKIM, folder spam |
| Pengguna terkunci "terlalu banyak percobaan" | Tunggu 15 menit (otomatis), atau admin mereset password |
