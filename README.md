# Naskara

Platform penulisan akademik berbasis web untuk mahasiswa Universitas Syiah Kuala.
Mahasiswa menulis melalui editor visual; backend mengubah dokumen terstruktur menjadi LaTeX dan PDF sesuai pedoman resmi yang telah diverifikasi.

> **Status:** M1–M8 selesai: PoC, foundation, template management, editor, rendering, komponen akademik, validasi & pilot, rilis & operasional. Siap pilot.
> Aturan pedoman FMIPA USK 2024 sudah diekstrak tetapi **belum diverifikasi** pemilik pedoman. Tidak ada nilai format yang boleh dianggap resmi sampai berstatus `approved`.

## Cara menjalankan aplikasi

Panduan lengkap (Google, kunci keamanan, produksi, masalah umum): **`docs/27-menjalankan-naskara.md`**.

### 1. Yang perlu dipasang
| Kebutuhan | Keterangan |
|---|---|
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows/macOS) atau Docker Engine + Compose v2 (Linux) | Database, penyimpanan berkas, API, dan worker PDF (LaTeX) |
| [Node.js 22 LTS](https://nodejs.org/) + npm | Menjalankan web (Next.js) |
| Git | Mengambil kode |
| RAM minimal 8 GB, disk kosong 15 GB | Image worker berisi TeX Live (besar) |

Python tidak wajib dipasang: API dan worker berjalan di dalam Docker.

### 2. Ambil kode
```bash
git clone https://github.com/Azuredeer/naskara.git
cd naskara
```

### 3. Jalankan layanan backend (sekali di awal)
Pastikan Docker Desktop sudah menyala, lalu dari folder utama repositori:
```bash
# database, redis, penyimpanan S3, API, dan worker PDF
docker compose up -d --build

# buat tabel database
docker compose run --rm api alembic upgrade head

# data awal: universitas & fakultas, pedoman + template FMIPA, FKP, FH, FT, FKG, dan FP, logo USK
docker compose run --rm api python -m app.cli seed-org
docker compose run --rm api python -m app.cli seed-fmipa
docker compose run --rm api python -m app.cli seed-fkp
docker compose run --rm api python -m app.cli seed-fh
docker compose run --rm api python -m app.cli seed-ft
docker compose run --rm api python -m app.cli seed-fkg
docker compose run --rm api python -m app.cli seed-fp
docker compose run --rm api python -m app.cli seed-assets

# akun super admin pertama (password akan ditanya)
docker compose run --rm -it api python -m app.cli create-superadmin --email admin@example.ac.id --name "Admin"
```
Build pertama bisa 20–40 menit karena worker mengunduh TeX Live; build berikutnya jauh lebih cepat.

### 4. Jalankan web
```bash
cd apps/web
npm install
npm run dev
```
Buka:
- Aplikasi: http://localhost:3000 (masuk dengan akun super admin di atas)
- Dokumentasi API: http://localhost:8000/api/docs

Untuk pemakaian sehari-hari (bukan mengubah kode), versi produksi web lebih cepat: `npm run build && npm start`.

### 5. Menghentikan dan menyalakan lagi
```bash
docker compose stop      # hentikan, data tetap ada
docker compose start     # nyalakan lagi
cd apps/web && npm run dev
```

### 6. Setelah menarik kode baru
```bash
git pull
docker compose up -d --build
docker compose run --rm api alembic upgrade head
cd apps/web && npm install && npm run dev
```

### 7. Masuk & daftar dengan Google (opsional)
Masuk sebagai super admin → **Admin → Pengaturan → Masuk & daftar dengan Google**, ikuti 3 langkah di halaman itu
(buat OAuth Client di Google Cloud Console, salin redirect URI, tempel Client ID & Secret), lalu tekan **Aktifkan**.
Tombol Google langsung muncul di halaman Masuk dan Daftar tanpa restart.

### 8. Menjalankan tes
```bash
docker compose run --rm api pytest                    # API
cd apps/web && npm run lint && npm test && npm run build   # web
```

Tanpa Docker: lihat `apps/api/README.md` dan `apps/web/README.md`.

## Produksi
Satu VPS + Docker Compose dengan Caddy (HTTPS otomatis) dan backup harian: `deploy/` dan panduan `docs/19-deploy.md`.
```bash
cd deploy && ./scripts/init.sh && nano .env && ./scripts/deploy.sh
```

## Dokumen acuan
- `USK_Academic_Writer_PRD_Technical_Handoff.docx` — PRD & arsitektur
- `USK_Academic_Writer_Development_Plan.xlsx` — roadmap, backlog, data model, risiko, acceptance tests
- `CLAUDE_HANDOFF_USK_Academic_Writer.md` — ringkasan instruksi kerja
- `docs/` — discovery, desain teknis, dan keputusan arsitektur

## Roadmap singkat
| Milestone | Fokus |
|---|---|
| M0 | Discovery & pedoman |
| M1 | Technical PoC: JSON → LaTeX → PDF |
| M2 | Foundation (repo, Docker, FastAPI, Next.js, PostgreSQL, auth) |
| M3 | Template Management v1 |
| M4 | Document model & editor |
| M5 | Rendering pipeline |
| M6 | Academic components |
| M7 | Validation & pilot |
| M8 | Release & operations |
