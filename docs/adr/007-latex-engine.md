# ADR-007 — Pemilihan engine LaTeX

**Status:** Terbuka — diputuskan setelah PoC M1

**Kandidat.** LuaLaTeX (utama) dan XeLaTeX (pembanding). Keduanya mendukung font OpenType via `fontspec`.

**Kriteria.** Kecocokan font yang diwajibkan pedoman, waktu kompilasi, stabilitas, keamanan (LuaLaTeX memiliki `\directlua` — harus diblokir dari input pengguna), dukungan Biber.

**Catatan.** pdfLaTeX tidak dipertimbangkan karena dukungan font sistem/Unicode terbatas.
