# Web — Next.js

Next.js 16 (App Router, Cache Components) + Tailwind 4. Browser hanya memanggil origin web; `/api/*` diteruskan ke
FastAPI lewat rewrite (`next.config.ts`), jadi cookie sesi tetap first-party.

```bash
cd apps/web
npm install
cp .env.example .env.local    # API_ORIGIN=http://localhost:8000
npm run dev                   # http://localhost:3000
npm run lint && npm test && npm run build
```

| Path | Isi |
|---|---|
| `/` | Halaman awal |
| `/login`, `/register` | Form auth (Client Component, `src/components/auth-form.tsx`) |
| `/dashboard` | Dilindungi `src/proxy.ts` (cek cookie) dan `requireMe()` (validasi sesi ke API) |
| `/documents/[id]` | **Editor dokumen** (Tiptap): navigasi section sesuai template, toolbar (judul, format, daftar, kutipan, tabel berjudul, gambar dari pemilih aset, halaman baru), data dokumen, panel kelengkapan & riwayat revisi, autosave, **panel PDF** (pratinjau/ekspor, status job, viewer, unduh, riwayat render) |
| `/admin/assets` | Aset institusi (logo per universitas/fakultas/prodi) |
| `/admin/guidelines`, `/admin/guidelines/[id]` | Pedoman: aturan + sumber (halaman, kutipan), verifikasi/setujui/tolak (satuan & massal), ubah aturan, isu K1–K13 |
| `/admin/templates`, `/admin/template-versions/[id]` | Template: impor JSON, versi baru, pemeriksaan syarat terbit, aturan & sumbernya, struktur, induk, alur ajukan → review → terbit → arsip |
| `/admin/org`, `/admin/users` | Super admin: struktur organisasi, pengguna & peran berscope |

Halaman admin hanya untuk staf (`template_admin`, `template_approver`, `super_admin`). Tombol aksi disembunyikan
berdasarkan peran dan scope (`src/lib/access.ts`), tetapi keputusan akhir tetap di API.

## Editor
- `src/lib/editor/convert.ts`: konversi murni JSON Tiptap ⇄ `document.schema.json` (nama node snake_case, id blok,
  allowlist node/mark). Node M6 (persamaan, sitasi, referensi silang, catatan kaki) dibawa utuh sebagai node read-only.
  Diuji bolak-balik terhadap `fixtures/dummy/document-fmipa.json` (`npm test`, Vitest).
- `src/lib/editor/extensions.ts`: ekstensi Tiptap yang dibatasi schema; `BlockId` menjaga id unik (mis. setelah Enter).
- `src/lib/editor/use-autosave.ts`: debounce 2 detik, satu permintaan pada satu waktu, retry backoff, 409 → dialog
  konflik (tanpa merge otomatis), judul tabel/gambar kosong ditahan sebelum dikirim.
- `src/lib/editor/local-draft.ts`: cadangan IndexedDB; ditawarkan untuk dipulihkan saat dokumen dibuka.

## Test end-to-end (Playwright)
Butuh PostgreSQL dengan database khusus e2e (skemanya dibuat ulang setiap run oleh `apps/api/scripts/e2e_seed.py`)
dan venv API di `apps/api/.venv` (atau `E2E_PYTHON`). API (port 8000) dan web (port 3000) dijalankan otomatis.
```bash
npm run build
E2E_DATABASE_URL=postgresql+psycopg://usk:usk@localhost:5432/usk_e2e npm run e2e
E2E_RENDER=1 ... npm run e2e   # juga uji render PDF (butuh TeX Live lokal; API dijalankan dengan RENDER_MODE=background)
```

> `AGENTS.md` dibuat otomatis oleh `next dev`/`create-next-app`.
