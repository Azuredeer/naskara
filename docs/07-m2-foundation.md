# Laporan M2 — Foundation

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-04 |
| Lingkup | Repo, Docker Compose, FastAPI, Next.js, PostgreSQL (migrasi 0001–0003), login, RBAC, audit, CI |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| `apps/api` | FastAPI + SQLAlchemy 2 + Alembic. Modul `auth` (register, login, logout, profil, ganti password), `access` (peran berscope, admin user & peran), `org` (universitas → fakultas → departemen → prodi, jenis dokumen), `audit`, `files` (tabel saja). CLI `create-superadmin` dan `seed-org` |
| Migrasi | 0001 organisasi + seed 3 jenis dokumen; 0002 users, sessions, role_assignments, audit_logs + trigger append-only; 0003 stored_files. Diuji naik → turun → naik; `alembic check` memastikan model = migrasi |
| `apps/web` | Next.js 16: halaman awal, login, daftar, dashboard (nama, NPM, peran, placeholder dokumen) |
| Infrastruktur | `docker-compose.yml` (PostgreSQL 16, api, web), Dockerfile api & web (non-root), database `usk_test` otomatis, GitHub Actions (api: ruff + pytest + alembic check; web: lint + build; poc: test cepat) |

## 2. Aturan integritas yang aktif di database

| # | Aturan | Diuji |
|---|---|---|
| C7 | `audit_logs` append-only (UPDATE, DELETE, TRUNCATE ditolak trigger) | ✅ |
| C10 | `scope_id` kosong tepat bila scope global | ✅ |
| C13 | Satu peran aktif unik per (user, peran, scope); boleh diberikan lagi setelah dicabut | ✅ |
| — | Email unik tanpa membedakan huruf besar/kecil | ✅ |
| — | Akun wajib punya password atau identitas SSO | ✅ |
| — | Checksum file berformat SHA-256 hex | ✅ |

## 3. Hasil pengujian

- **API: 35 test lulus** terhadap PostgreSQL 16 sungguhan (auth, CSRF, origin, sesi kedaluwarsa/dicabut, akun nonaktif, RBAC berscope + hierarki, admin, audit, constraint DB, CLI).
- **Web:** lint dan `next build` lulus.
- **End-to-end** (API + web berjalan, lewat port 3000): dashboard tanpa login dialihkan ke `/login`; daftar → langsung masuk dan dashboard menampilkan nama & peran; logout tanpa token CSRF ditolak 403; setelah logout, sesi lama tidak bisa dipakai lagi.

> Docker belum terpasang saat M2 dikerjakan. Test dijalankan dengan PostgreSQL 16 portabel sementara; `docker-compose.yml` dan Dockerfile **belum diuji** dan perlu dicoba setelah Docker Desktop terpasang.

## 4. Penyesuaian terhadap desain

| Desain | Implementasi | Alasan |
|---|---|---|
| Email `citext`, extension `pgcrypto` | `text` + `UNIQUE (lower(email))`; UUIDv7 dari aplikasi | Tidak bergantung extension; ERD diperbarui ke v0.2 |
| Hapus user | User yang punya jejak audit tidak dapat dihapus permanen (trigger append-only menolak `SET NULL`) | Konsisten dengan C7; nonaktifkan dengan status `disabled` |

## 5. Belum termasuk / catatan

| Hal | Rencana |
|---|---|
| Pembatasan laju (rate limit) login | Sebelum pilot (M7), di reverse proxy atau Redis |
| Verifikasi email & reset password lewat email | Butuh layanan email; keputusan PO |
| SSO USK | Kolom `external_provider/subject` sudah ada; menunggu detail dari USK |
| Halaman admin di web (kelola org & peran) | Saat ini lewat API/OpenAPI; UI admin dibuat bersama TMS di M3 |
| Departemen & prodi pilot | `seed/org.json` baru berisi USK & FMIPA; ditambah setelah prodi pilot diputuskan |
| Redis, MinIO | M5 |
