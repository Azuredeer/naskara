# ADR-010 — Sesi cookie HttpOnly + CSRF

**Status:** Diterima

**Keputusan.** Login menghasilkan sesi server-side dengan cookie `HttpOnly; Secure; SameSite=Lax` + token CSRF untuk request yang mengubah data. Password di-hash Argon2. RBAC berscope melalui `role_assignments`.

**Konsekuensi.** Token tidak terpapar ke JavaScript. SSO USK (bila tersedia) dapat ditambahkan sebagai penyedia identitas tanpa mengubah model sesi.
