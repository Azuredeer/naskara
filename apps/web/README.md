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

> `AGENTS.md` dibuat otomatis oleh `next dev`/`create-next-app`.
