# Laporan — Pengetatan sandbox render

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Alasan | Aplikasi akan dipakai banyak kampus dan dikomersialkan; worker render menjalankan LaTeX atas isi yang ditulis pengguna. Isolasi lapis kedua harus kuat walaupun escaping teks (lapis pertama) suatu hari bocor |

## Isolasi yang sudah ada sebelumnya

- Teks pengguna selalu di-escape (`\ { } $ & # % _ ~ ^` termasuk trik `^^5c`), persamaan memakai allowlist (mathguard), `-no-shell-escape`, `openin_any=r`, `openout_any=p`.
- Container worker: user non-root, root FS read-only, direktori kerja di tmpfs, **tanpa jaringan**, `cap_drop: ALL`, `no-new-privileges`, batas PID/memori/CPU.

## Celah yang ditutup (`services/renderer/uskrender/compiler.py`)

| Celah | Perbaikan |
|---|---|
| Proses LaTeX/biber **mewarisi seluruh environment worker** (DATABASE_URL, kunci S3, password SMTP, …). Bila escaping bocor, Lua di LuaLaTeX dapat membacanya (`os.getenv`) | Lingkungan dibangun dari **allowlist** (PATH, HOME, cache font/TEXMF, locale, variabel sistem Windows untuk development) + pengaturan kpathsea. `TEXINPUTS` dan semua rahasia tidak diteruskan |
| **Tanpa batas sumber daya per proses**: satu dokumen dapat menghabiskan seluruh jatah worker yang dipakai bersama job lain | rlimit per proses (Linux): memori `RENDER_MEMORY_MB` (bawaan 1024 MB; worker 2 job × 1 GB = batas container 2 GB), CPU = batas waktu langkah + 5 dtk, ukuran berkas 256 MB, core dump 0. Pelanggaran → kode `RESOURCE_LIMIT` dengan pesan yang ramah |
| Saat waktu habis hanya proses utama yang dimatikan | Setiap langkah berjalan di **grup proses sendiri**; saat timeout seluruh grup dimatikan (termasuk proses anak biber/perl) |

**Opsi yang diuji dan ditolak:** mode `--safer` LuaTeX (menutup pustaka `io`/`os` di Lua) **membuat kompilasi gagal**: luaotfload tidak dapat memuat font (`Font \TU/lmr/m/n/12 … not loadable`). Diuji dengan TeX Live 2023 pada dokumen FMIPA lengkap; tanpa `--safer` kompilasi berhasil.

## Pengujian

| Uji | Hasil |
|---|---|
| Renderer (Windows, TeX Live lokal) | 7 lulus termasuk kompilasi FMIPA lengkap & kalibrasi spasi (environment bersih tidak merusak kompilasi) |
| Renderer (Linux, container `python:3.11-slim`, user non-root) | 4 test isolasi lulus: rahasia tidak masuk environment LaTeX; proses anak mendapat rlimit (memori 512 MB, CPU 15 dtk, berkas 256 MB, core 0) sementara proses induk tidak; timeout mematikan seluruh grup proses (proses latar tidak sempat menulis berkas); proses yang meminta 600 MB dengan batas 256 MB dihentikan (`MemoryError`) |
| **Image worker sungguhan** (TeX Live, `--network none`, `--read-only`, `--cap-drop ALL`, tmpfs, `DATABASE_URL` rahasia disisipkan) | Dokumen FMIPA 22 halaman berhasil dalam 33 dtk dengan batas 1 GB; `DATABASE_URL` **tidak** terlihat oleh LaTeX. Ruang aman: kompilasi yang sama tetap berhasil pada batas **512 MB dan 256 MB** (batas 1 GB ≥ 4× kebutuhan dokumen normal) |
| API | Test rendering (termasuk render PDF sungguhan) tetap lulus |

## Belum dilakukan (dicatat)

- Container terpisah per job render (isolasi antar-job penuh) butuh akses ke Docker daemon dari worker, yang justru menambah risiko besar, atau runtime seperti gVisor di host. Ditunda sampai skala komersial membutuhkannya. Saat ini isolasi antar-job dalam satu container dijaga oleh direktori kerja terpisah, user non-root, escaping, dan rlimit.
