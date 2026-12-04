# API — FastAPI

Modular monolith (ADR-001): `app/modules/{auth,access,org,audit,files,guidelines,templates}`. Logika template
bersama (validasi, gating publish, resolusi inheritance) ada di `packages/core` (`uskcore`). Skema database mengikuti `docs/06-erd-database.md`.

## Menjalankan tanpa Docker
Butuh PostgreSQL 16 yang sudah berjalan.
```bash
cd apps/api
python -m venv .venv
.venv/Scripts/python -m pip install -c requirements.lock -e ../../packages/core -e ../../services/renderer -e ".[dev]"
cp .env.example .env                                  # sesuaikan DATABASE_URL
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m app.cli seed-org
.venv/Scripts/python -m app.cli seed-fmipa        # pedoman FMIPA USK 2024 (85 aturan, K1–K13) + template draft
.venv/Scripts/python -m app.cli create-superadmin --email admin@example.ac.id --name "Admin"
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

## Test
Memakai PostgreSQL sungguhan agar trigger dan constraint ikut teruji. `TEST_DATABASE_URL` harus menunjuk database
yang **namanya mengandung `test`**: skemanya dihapus dan dibuat ulang di awal sesi.
```bash
TEST_DATABASE_URL=postgresql+psycopg://usk:usk@localhost:5432/usk_test .venv/Scripts/python -m pytest
.venv/Scripts/python -m ruff check .
.venv/Scripts/python -m alembic check      # model ORM dan migrasi harus sinkron
```

## Keamanan sesi (ADR-010)
- Cookie `usk_session`: `HttpOnly; SameSite=Lax` (`Secure` di luar development). DB hanya menyimpan SHA-256 token.
- Request yang mengubah data wajib mengirim header `X-CSRF-Token` berisi nilai cookie `usk_csrf`, dan `Origin`
  (bila ada) harus termasuk `ALLOWED_ORIGINS`.
- Password di-hash Argon2id. Login gagal memberi pesan yang sama untuk email terdaftar maupun tidak, dan tercatat di audit log.
- Mengganti password mencabut semua sesi lain.

## Endpoint
| Method | Path | Akses |
|---|---|---|
| POST | `/api/v1/auth/register` | publik; mendapat peran `student` global |
| POST | `/api/v1/auth/login`, `/logout`, `/change-password` | publik / login |
| GET | `/api/v1/auth/me` | login |
| GET | `/api/v1/org`, `/api/v1/document-types` | login |
| POST | `/api/v1/admin/{universities,faculties,departments,study-programs}` | `super_admin` |
| GET | `/api/v1/admin/users`, `/api/v1/admin/audit-logs` | `super_admin` |
| POST/DELETE | `/api/v1/admin/users/{id}/roles`, `/api/v1/admin/role-assignments/{id}` | `super_admin` |
| GET | `/api/health` | publik |

**Pedoman (M3a)** — `template_admin` (ubah) / `template_approver` (verifikasi) di scope pedoman:

| Method | Path | Isi |
|---|---|---|
| GET/POST | `/api/v1/admin/guidelines` | Daftar (dengan jumlah aturan per status & isu terbuka) / buat |
| GET/PATCH | `/api/v1/admin/guidelines/{id}` | Detail / ubah metadata & status |
| GET/POST | `/api/v1/admin/guidelines/{id}/rules` | Aturan + provenance (filter `status`, `rule_key`) / tambah |
| PATCH | `/api/v1/admin/guideline-rules/{id}` | Ubah nilai/sumber → status kembali `extracted` |
| POST | `/api/v1/admin/guideline-rules/{id}/decision` | `verify`, `approve`, `reject` (wajib catatan), `deprecate` |
| GET/POST | `/api/v1/admin/guidelines/{id}/issues` | Konflik pedoman (K1–K13) |
| POST | `/api/v1/admin/guideline-issues/{id}/decision` | Catat keputusan (`provisional`/`resolved`) |

**Template (M3a)** — `template_admin` (draft) / `template_approver` (review & publish) di scope template:

| Method | Path | Isi |
|---|---|---|
| GET/POST | `/api/v1/admin/templates` | Daftar / buat template + versi draft pertama |
| POST | `/api/v1/admin/templates/import` | Impor snapshot `template.schema.json` (aturan ditautkan ke pedoman lewat kodenya) |
| POST | `/api/v1/admin/templates/{id}/versions` | Versi baru (salinan draft dari versi lain) |
| GET/PATCH/DELETE | `/api/v1/admin/template-versions/{id}` | Detail (aturan + sumber, struktur, induk, review) / ubah / hapus draft |
| GET | `.../{id}/snapshot`, `.../{id}/check` | Snapshot hasil resolusi; syarat render & publikasi |
| PUT | `.../{id}/structure`, `.../{id}/rules/{rule_key}`, `.../{id}/extends` | Ubah isi draft |
| POST | `.../{id}/submit`, `.../{id}/reviews`, `.../{id}/publish`, `.../{id}/archive` | Alur kerja |
| GET | `/api/v1/templates/published`, `/api/v1/templates/versions/{id}` | Untuk semua pengguna login: versi published & snapshot bekunya |

**Dokumen (M4a)** — hanya pemilik (dokumen orang lain dijawab 404):

| Method | Path | Isi |
|---|---|---|
| GET/POST | `/api/v1/documents` | Daftar dokumen saya / buat dari versi template **published** (section wajib & kerangka subjudul dibuat otomatis, metadata diisi dari profil & template) |
| GET/DELETE | `/api/v1/documents/{id}` | Konten head + `head_version` / hapus (soft) |
| PATCH | `/api/v1/documents/{id}` | Autosave `{base_version, content}`; 409 `version_conflict` + salinan server bila kalah cepat (ADR-009) |
| GET | `.../{id}/template` | Snapshot beku template yang dikunci dokumen |
| GET | `.../{id}/validation` | Laporan kelengkapan (errors/warnings) terhadap template |
| GET/POST | `.../{id}/revisions` | Riwayat / simpan revisi manual (deduplikasi) |
| GET | `.../{id}/revisions/{rev}` | Isi revisi |
| POST | `.../{id}/revisions/{rev}/restore` | Pulihkan (keadaan sebelumnya disimpan sebagai revisi `restore`) |
| GET/POST | `.../{id}/assets` | Daftar / unggah gambar PNG/JPEG (maks. 10 MB, di-re-encode, metadata dibuang) |
| GET/DELETE | `.../{id}/assets/{asset}/file`, `.../{id}/assets/{asset}` | Ambil file / hapus (ditolak bila masih dipakai) |

Validasi dokumen dua lapis (`uskcore.document`): **simpan** hanya menolak hal yang merusak integritas atau keamanan
(bentuk JSON, ID unik, section tak dikenal, aset/referensi asing, persamaan di luar allowlist). Dokumen yang belum
lengkap tetap bisa disimpan. **Kelengkapan** (section wajib, metadata, referensi silang, aturan isi) dilaporkan dan
menjadi syarat render di M5.

Storage file: `STORAGE_BACKEND=local` menyimpan ke `STORAGE_LOCAL_DIR` (default `var/storage`); backend S3/MinIO di M5.

**Render (M5a)** — hanya pemilik dokumen:

| Method | Path | Isi |
|---|---|---|
| POST | `/api/v1/documents/{id}/renders` | `{kind: preview \| export}` → 202 + job. Ditolak 422 `document_incomplete` bila kelengkapan belum terpenuhi. Membuat revisi `render`; memakai cache bila isi, template, referensi, aset, layout pack, dan versi renderer sama |
| GET | `/api/v1/documents/{id}/renders`, `/api/v1/renders/{job}` | Riwayat / status job (`queued → running → succeeded \| failed`, kode error ramah pengguna) |
| GET | `/api/v1/renders/{job}/pdf[?download=1]` | PDF dari storage |

**Aset institusi & PDF pedoman (M5a)**: `GET/POST /api/v1/admin/institution-assets` (logo, di-re-encode), `GET .../{id}/file`,
`POST/GET /api/v1/admin/guidelines/{id}/file` (PDF maks. 50 MB).

Worker: `celery -A app.worker worker` (image `services/renderer/Dockerfile`). `RENDER_MODE=background` menjalankan render di proses API
setelah respons (dev/e2e tanpa Redis; butuh TeX Live lokal); `inline` untuk pytest.

Dependensi dipasang dengan constraint `requirements.lock` (versi persis, termasuk transitif) agar image Docker sama dengan
lingkungan yang lulus test.

**Komponen akademik (M6a)** — milik pengguna:

| Method | Path | Isi |
|---|---|---|
| GET/POST | `/api/v1/references` | Pustaka referensi (cari `?q=`) / tambah (divalidasi `reference.schema.json`, DOI dinormalkan & unik) |
| GET/PUT/DELETE | `/api/v1/references/{id}` | Detail / ubah / hapus (409 `reference_in_use` bila masih dikutip) |
| GET | `/api/v1/references/{id}/usage` | Dokumen yang mengutip |
| GET | `/api/v1/documents/{id}/numbering` | Nomor yang akan dicetak (`uskcore.numbering`) |
| POST | `/api/v1/math/check` | Validasi persamaan (allowlist renderer) |

Aturan alur kerja: hanya draft yang bisa diubah. Pembuat versi tidak boleh me-review atau menerbitkannya. Publish
butuh review `approve` setelah pengajuan terakhir dan lolos `publish_blockers`. Snapshot dibekukan bersama `content_hash`.
Semua ini dijaga service **dan** trigger DB (migrasi 0005).

Format error selalu `{"error": {"code", "message", "details"}}`. OpenAPI: `/api/docs` (non-production).
