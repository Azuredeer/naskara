# ADR-003 — Document schema berbasis ProseMirror JSON

**Status:** Diterima

**Konteks.** Editor memakai Tiptap (ProseMirror). Format penyimpanan yang berbeda jauh membuat konversi lossy.

**Keputusan.** Dokumen = `metadata` + `sections[]`; tiap section punya `section_key` (sesuai structure template) dan `content` berbentuk ProseMirror JSON dengan node allowlist. Tidak ada node raw LaTeX/HTML. Block node punya `id` stabil. Nomor (bab/gambar/tabel/persamaan) tidak disimpan.

**Konsekuensi.** Tiptap JSON hampir langsung tersimpan; validator menolak node/mark tak dikenal. Isi `equation` adalah satu-satunya input bernuansa LaTeX dan wajib lewat allowlist perintah.
