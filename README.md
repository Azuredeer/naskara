# USK Academic Writer

Platform penulisan akademik berbasis web untuk mahasiswa Universitas Syiah Kuala.
Mahasiswa menulis melalui editor visual; backend mengubah dokumen terstruktur menjadi LaTeX dan PDF sesuai pedoman resmi yang telah diverifikasi.

> **Status:** M5 — Rendering pipeline (worker LaTeX terisolasi, storage S3, cache). M1–M4 selesai: PoC, foundation, template management, editor dokumen.
> Aturan pedoman FMIPA USK 2024 sudah diekstrak tetapi **belum diverifikasi** pemilik pedoman. Tidak ada nilai format yang boleh dianggap resmi sampai berstatus `approved`.

## Menjalankan (development)
```bash
docker compose up -d --build
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.cli seed-org
docker compose run --rm api python -m app.cli seed-fmipa
docker compose run --rm api python -m app.cli seed-assets
docker compose run --rm -it api python -m app.cli create-superadmin --email admin@example.ac.id --name "Admin"
```
Web: http://localhost:3000 · Dokumentasi API: http://localhost:8000/api/docs · Test API: `docker compose run --rm api pytest`

Tanpa Docker: lihat `apps/api/README.md` dan `apps/web/README.md`.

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
