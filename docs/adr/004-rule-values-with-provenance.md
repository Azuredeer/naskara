# ADR-004 — Nilai aturan dengan provenance & gating publish

**Status:** Diterima

**Konteks.** Pedoman USK belum tersedia; aturan tidak boleh dikarang dan harus dapat ditelusuri (FR-013).

**Keputusan.** Setiap nilai aturan di template = `{ value, status, source }`. `value: null` berarti unknown. Status: `unknown | extracted | verified | approved | deprecated | dummy`. Template version tidak dapat dipublikasikan bila ada rule `required` yang `null` atau bukan `approved`. Template `is_dummy` ditolak publish di production.

**Konsekuensi.** Renderer bisa berjalan dengan data DUMMY untuk pengembangan, tetapi tidak ada jalur untuk menerbitkan nilai tanpa sumber.
