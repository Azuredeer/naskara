# Architecture Decision Records

Format: Konteks → Keputusan → Konsekuensi. Status: Diusulkan / Diterima / Digantikan.

| ADR | Judul | Status |
|---|---|---|
| [001](001-modular-monolith.md) | Modular monolith + render worker terpisah | Diterima |
| [002](002-json-schema-source-of-truth.md) | JSON Schema sebagai sumber kebenaran | Diterima |
| [003](003-document-schema-prosemirror.md) | Document schema berbasis ProseMirror JSON | Diterima |
| [004](004-rule-values-with-provenance.md) | Nilai aturan dengan provenance & gating publish | Diterima |
| [005](005-inheritance-resolved-at-publish.md) | Inheritance diresolusi saat publish | Diterima |
| [006](006-config-driven-generator.md) | Generator semantik + layout pack | Diterima |
| [007](007-latex-engine.md) | Pemilihan engine LaTeX | Terbuka (PoC) |
| [008](008-render-queue.md) | Celery + Redis untuk antrean render | Diterima |
| [009](009-autosave-optimistic-concurrency.md) | Autosave head + optimistic concurrency | Diterima |
| [010](010-session-auth.md) | Sesi cookie HttpOnly + CSRF | Diterima |
