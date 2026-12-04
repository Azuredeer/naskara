# Web — Next.js

Next.js 16 (App Router, Cache Components) + Tailwind 4. Browser hanya memanggil origin web; `/api/*` diteruskan ke
FastAPI lewat rewrite (`next.config.ts`), jadi cookie sesi tetap first-party.

```bash
cd apps/web
npm install
cp .env.example .env.local    # API_ORIGIN=http://localhost:8000
npm run dev                   # http://localhost:3000
npm run lint && npm run build
```

| Path | Isi |
|---|---|
| `/` | Halaman awal |
| `/login`, `/register` | Form auth (Client Component, `src/components/auth-form.tsx`) |
| `/dashboard` | Dilindungi `src/proxy.ts` (cek cookie) dan `requireMe()` (validasi sesi ke API) |
| `/admin/guidelines`, `/admin/guidelines/[id]` | Pedoman: aturan + sumber (halaman, kutipan), verifikasi/setujui/tolak (satuan & massal), ubah aturan, isu K1–K13 |
| `/admin/templates`, `/admin/template-versions/[id]` | Template: impor JSON, versi baru, pemeriksaan syarat terbit, aturan & sumbernya, struktur, induk, alur ajukan → review → terbit → arsip |
| `/admin/org`, `/admin/users` | Super admin: struktur organisasi, pengguna & peran berscope |

Halaman admin hanya untuk staf (`template_admin`, `template_approver`, `super_admin`). Tombol aksi disembunyikan
berdasarkan peran dan scope (`src/lib/access.ts`), tetapi keputusan akhir tetap di API.

## Test end-to-end (Playwright)
Butuh PostgreSQL dengan database khusus e2e (skemanya dibuat ulang setiap run oleh `apps/api/scripts/e2e_seed.py`)
dan venv API di `apps/api/.venv` (atau `E2E_PYTHON`). API (port 8000) dan web (port 3000) dijalankan otomatis.
```bash
npm run build
E2E_DATABASE_URL=postgresql+psycopg://usk:usk@localhost:5432/usk_e2e npm run e2e
```

> `AGENTS.md` dibuat otomatis oleh `next dev`/`create-next-app`.
