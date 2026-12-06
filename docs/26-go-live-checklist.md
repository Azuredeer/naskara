# 26. Checklist go-live (VPS)

Panduan teknis lengkap ada di `docs/19-deploy.md`. Checklist ini memastikan semua fitur terbaru siap di produksi.

## Status pengujian sebelum rilis (6 Des 2026)

| Suite | Hasil |
|---|---|
| API (pytest, semua berkas) | lulus |
| Paket inti `uskcore` | lulus |
| Renderer (termasuk kompilasi LaTeX sungguhan) | lulus; 3 test khusus Linux (batas sumber daya proses) dilewati di Windows |
| Web: unit (Vitest) | 38 lulus |
| Web: typecheck & lint | bersih |
| E2E (Playwright, 12 berkas) | 37 lulus, ditambah test PDF sungguhan (`E2E_RENDER=1`) lulus |

## Perubahan sejak rilis terakhir yang menyentuh deploy

- **Migrasi database** 0012 (`render_kind` + `draft`) dan 0013 (`render_outputs.warnings`). Dijalankan otomatis oleh `deploy/scripts/deploy.sh` (backup dulu bila sudah berjalan).
- **Worker render**: memakai `draftwatermark` dan `tabularx`, sudah tersedia di paket Debian `texlive-latex-extra` / `texlive-latex-base` pada `services/renderer/Dockerfile`, jadi tidak perlu perubahan.
- **Cache berkas bantu LaTeX** per dokumen tersimpan di bucket S3 (`render-warm/<dokumen>/<versi>.zip`, ±50 KB/dokumen). Dihapus saat dokumen dihapus. Hilang/rusak → render dari nol, tetap benar.
- **Render per dokumen diserialkan** (advisory lock PostgreSQL), dan status "Sedang dibuat" di-commit segera. Worker Celery dan mode latar memakai `execute_job` yang sama.
- **Draf disiapkan otomatis** setelah pengguna diam 1 menit (maks. sekali per 3 menit per editor terbuka). Dilewati bila dokumen sedang dirender.
- **Web**: font (Plus Jakarta Sans, Source Serif 4, Bricolage Grotesque) diunduh `next/font` **saat build**, sehingga build image web butuh internet. Peramban pengguna tidak memuat apa pun dari Google.
- **Pustaka baru web**: `lucide-react`, `motion`, `gsap` + `@gsap/react` (lisensi Standard no-charge GSAP: boleh komersial). Sudah ada di `package-lock.json`.

## Langkah rilis

1. [ ] VPS: Docker + Compose terpasang; domain mengarah ke IP VPS; port 80/443 terbuka.
2. [ ] `cd deploy && ./scripts/init.sh` (sekali), lalu lengkapi `deploy/.env`: `DOMAIN`, `ACME_EMAIL`, SMTP (`MAIL_BACKEND=smtp`, `SMTP_*`, `MAIL_FROM`).
3. [ ] `./scripts/deploy.sh`: build → `check-config` → backup → migrasi → jalankan.
4. [ ] Instalasi pertama:
   ```
   docker compose -f docker-compose.prod.yml --env-file .env run --rm api python -m app.cli seed-org
   docker compose -f docker-compose.prod.yml --env-file .env run --rm api python -m app.cli seed-fmipa
   docker compose -f docker-compose.prod.yml --env-file .env run --rm api python -m app.cli seed-assets
   docker compose -f docker-compose.prod.yml --env-file .env run --rm -it api python -m app.cli create-superadmin --email <email> --name "<nama>"
   ```
5. [ ] Admin → Organisasi: isi **gelar lulusan** tiap prodi FMIPA (tidak tercantum di pedoman 2024, sengaja dikosongkan).
6. [ ] Admin → Pedoman FMIPA: unggah PDF panduan resmi, klik **Periksa semua kutipan**, perbaiki 3 kutipan daftar isi yang tidak verbatim.
7. [ ] Template FMIPA: ajukan review → approver menyetujui → **Terbitkan** (versi seed masih DRAF/belum diverifikasi; PDF diberi penanda "ATURAN TEMPLATE BELUM DIVERIFIKASI" sampai semua aturan disetujui).

## Uji asap setelah rilis

- [ ] `https://<domain>/`: beranda tampil; `/templates`: katalog FMIPA dengan 8 prodi.
- [ ] Daftar akun baru → email verifikasi/reset terkirim lewat SMTP.
- [ ] Buat dokumen → tulis di BAB I → progres naik; **Unduh draf PDF** (render pertama ±30 dtk di VPS 2 vCPU; berikutnya ±10 dtk).
- [ ] Dokumen lengkap → **Buat pratinjau PDF** → PDF terbuka otomatis; panel menampilkan "✓ Semua teks di dalam batas kertas".
- [ ] Backup harian: `docker compose ... run --rm backup backup.sh` berhasil; berkas tersimpan 14 hari.

## Kapasitas (perkiraan, 1 VPS)

- Worker render: `cpus: 2`, `mem_limit: 2g`. Satu kompilasi LuaLaTeX ±0,5–1 GB dan 8–30 dtk.
- Celery berjalan paralel per CPU, sedangkan satu dokumen tetap satu per satu.
- Bila antrean sering panjang pada jam sibuk, tambah vCPU/RAM atau naikkan concurrency worker.
