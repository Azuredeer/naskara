# ADR-002 — JSON Schema sebagai sumber kebenaran

**Status:** Diterima

**Konteks.** Document & template schema dipakai frontend (TypeScript), API & renderer (Python). Definisi ganda akan menyimpang.

**Keputusan.** Schema ditulis sebagai JSON Schema (draft 2020-12) di `packages/schemas/`. Model Pydantic dan tipe TypeScript di-*generate* dari sana. Setiap schema punya `schema_version` semver.

**Konsekuensi.** Satu tempat untuk mengubah kontrak; CI memeriksa artefak generate tidak usang. Aturan yang tidak bisa diekspresikan JSON Schema (mis. `section_key` harus ada di template) divalidasi di kode Python dan dites.
