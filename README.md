# USK Academic Writer

Platform penulisan akademik berbasis web untuk mahasiswa Universitas Syiah Kuala.
Mahasiswa menulis melalui editor visual; backend mengubah dokumen terstruktur menjadi LaTeX dan PDF sesuai pedoman resmi yang telah diverifikasi.

> **Status:** M0 — Discovery & pengumpulan pedoman.
> Pedoman resmi USK belum tersedia. Tidak ada nilai format (margin, font, spasi, struktur bab, sitasi) yang boleh dianggap resmi sampai diverifikasi.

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
