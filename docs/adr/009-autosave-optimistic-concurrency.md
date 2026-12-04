# ADR-009 — Autosave head + optimistic concurrency

**Status:** Diterima

**Keputusan.** `documents.content_json` menyimpan konten terkini dengan `head_version`. Autosave (debounce ±2 detik, retry backoff) mengirim `base_version`; bila tidak cocok → `409 Conflict`. `document_revisions` dibuat saat render diminta dan periodik, bukan tiap autosave. Draft lokal di IndexedDB sebagai cadangan.

**Konsekuensi.** Tabel revisi tidak membengkak; render selalu reproducible karena merujuk revisi. Tidak ada merge otomatis di MVP.
