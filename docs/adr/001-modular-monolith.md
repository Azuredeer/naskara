# ADR-001 — Modular monolith + render worker terpisah

**Status:** Diterima (PRD §8)

**Konteks.** Tim kecil, MVP satu prodi. Kompilasi LaTeX berat dan berisiko keamanan.

**Keputusan.** Satu aplikasi FastAPI dengan modul berbatas jelas (`auth`, `access`, `org`, `guidelines`, `templates`, `documents`, `assets`, `references`, `rendering`, `audit`). Kompilasi LaTeX di proses/container terpisah (`services/renderer`) melalui antrean.

**Konsekuensi.** Deploy sederhana; modul berkomunikasi hanya lewat service publik agar bisa dipisah kelak. Worker dapat di-scale dan diisolasi tanpa memengaruhi API.
