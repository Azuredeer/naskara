# ADR-008 — Celery + Redis untuk antrean render

**Status:** Diterima (PRD §8)

**Keputusan.** Render job dimasukkan ke Redis dan dikerjakan worker Celery di container renderer. Status job disimpan di PostgreSQL (`render_jobs`), bukan hanya di broker.

**Konsekuensi.** Teknologi matang dan umum. Celery tidak didukung resmi di Windows — worker dijalankan di Docker/Linux. Alternatif lebih ringan (RQ, Dramatiq) dapat dipertimbangkan ulang bila kebutuhan tetap sederhana.
