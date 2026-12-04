# ADR-006 — Generator semantik + layout pack (config-driven)

**Status:** Diterima

**Konteks.** Perubahan aturan format tidak boleh memerlukan perubahan kode generator.

**Keputusan.** Generator Python memetakan IR → macro LaTeX semantik (`\uskFigure`, `\uskTable`, …) tanpa nilai format. Layout pack (template Jinja2) mengubah `resolved_config` menjadi preamble LaTeX. Template version menyimpan nama + versi layout pack.

**Konsekuensi.** Mengubah nilai = ubah config. Menambah *jenis* parameter baru = ubah registry + layout pack (perubahan kode yang direview). Dibuktikan oleh test PoC: dua config berbeda → PDF berbeda, kode sama.
