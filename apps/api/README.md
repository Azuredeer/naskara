# API — FastAPI

Modular monolith (ADR-001): `app/modules/{auth,access,org,audit,files}`. Skema database mengikuti `docs/06-erd-database.md`.

## Menjalankan tanpa Docker
Butuh PostgreSQL 16 yang sudah berjalan.
```bash
cd apps/api
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"     # Windows (Linux/macOS: .venv/bin/python)
cp .env.example .env                                  # sesuaikan DATABASE_URL
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -m app.cli seed-org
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

## Endpoint (M2)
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

Format error selalu `{"error": {"code", "message", "details"}}`. OpenAPI: `/api/docs` (non-production).
