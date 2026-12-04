# Laporan M5a — Pipeline Render (backend)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Docker terpasang dan stack terverifikasi; mesin render `uskrender`; worker Celery terisolasi; storage S3; migrasi 0007; API render; aset institusi & PDF pedoman |
| Keputusan PO | PDF di `template/` resmi (di-commit); prodi pilot ditentukan admin; logo diambil dari template resmi |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| Docker | Docker Desktop terpasang (WSL2). Stack M2–M4 terverifikasi pertama kali: migrasi, seed, **94 test API lulus di dalam container** |
| `services/renderer` (`uskrender`) | Generator & compiler dipindah dari PoC menjadi paket; validasi lewat `uskcore`; layout pack dipindah ke `services/renderer/layout_packs` (PoC menunjuk ke sana) |
| Worker | Celery + Redis (ADR-008). Image: kode API + `uskrender` + TeX Live 2024/25 (Debian trixie) + font TeX Gyre + babel-indonesian. `acks_late`, retry hanya untuk error infrastruktur |
| Isolasi worker | Non-root, root FS read-only, `/tmp` tmpfs, jaringan Docker internal (tanpa internet), `cap_drop: ALL`, `no-new-privileges`, batas 2 CPU / 2 GB / 256 PID; `-no-shell-escape`, `openin_any=r`, `openout_any=p` |
| Storage | Backend `S3Storage` (boto3) di samping `LocalStorage`. Docker memakai **SeaweedFS** (S3 API, Apache-2.0) |
| Migrasi 0007 | `render_jobs`, `render_outputs` |
| API render | Minta render (preview/ekspor), status job, riwayat, unduh/tampilkan PDF. Render selalu dari **revisi beku** (alasan `render`) |
| Cache | Kunci = SHA-256 dari isi revisi, `content_hash` template, layout pack, versi renderer, referensi yang dikutip, serta checksum aset & logo. Preview kedaluwarsa 24 jam; ekspor dengan isi sama memakai hasil yang sama dan membuatnya permanen |
| Error | Kode ramah pengguna (`CONTENT_INVALID`, `REFERENCE_INVALID`, `RENDER_FAILED`, `RENDER_TIMEOUT`, `DOCUMENT_TOO_LARGE`, `INTERNAL`). Log kompilasi disimpan internal, tidak ditampilkan |
| Aset institusi | Upload logo per scope (di-re-encode); render memilih logo dari scope paling spesifik (prodi → fakultas → universitas). `seed-assets` memuat logo USK yang diekstrak dari halaman judul template resmi |
| PDF pedoman | Upload/unduh per pedoman (maks. 50 MB, cek magic `%PDF-`) |
| Reproduktibilitas | `requirements.lock`: versi persis semua dependensi (termasuk transitif), dipakai di kedua Dockerfile dan CI |

## 2. Hasil pengujian

| Lapisan | Hasil |
|---|---|
| API (lokal, dengan TeX Live) | **100 test lulus**, termasuk 6 test render: PDF FMIPA 22 halaman, cache hit, ekspor permanen, isi berubah → render baru, akses lintas pengguna 404, logo, referensi tidak valid, upload aset & PDF |
| API (di container) | 96 lulus + 2 dilewati (butuh TeX; render di container dikerjakan worker) |
| `uskrender` | 4 test (termasuk kompilasi PDF) |
| **Smoke end-to-end Docker** | API → Redis → worker → SeaweedFS → API: template diterbitkan, dokumen lengkap dengan gambar, render **sukses 22 halaman dalam 48 detik**, PDF terunduh, logo USK tercetak di halaman judul, permintaan kedua **cache HIT** (`apps/api/scripts/smoke_render.py`) |

## 3. Masalah yang ditemukan & diperbaiki

| Masalah | Penyebab | Perbaikan |
|---|---|---|
| Instalasi Docker gagal (kode -5) | Folder sisa instalasi lama di `C:\ProgramData\DockerDesktop` bukan milik admin | Dihapus dalam proses elevated, lalu instalasi ulang |
| Image MinIO tidak dapat diunduh | MinIO tidak lagi menerbitkan image komunitas di registry publik | Diganti SeaweedFS (S3 API); kode storage tidak berubah |
| API 500 di container, lulus di lokal | `opentelemetry-api` 1.46 (transitif dari FastAPI) tidak kompatibel | `requirements.lock` dengan versi teruji (1.45.3) |
| `luaotfload` gagal di Linux | `openin_any=p` menolak path absolut ke data Unicode TeX Live | `openin_any=r` (baca), `openout_any=p` tetap (tulis) |
| Font & paket TeX hilang | Paket Debian terpisah (`fonts-texgyre*`, `texlive-lang-other`, `texlive-plain-generic`) | Ditambahkan sebagai layer terpisah |
| Render crash bila compiler tidak ada | Exception tak terduga tidak ditangani | Job ditandai `failed` dengan kode `INTERNAL` |

## 4. Catatan keamanan

Desain awal meminta kompilasi di container `network_mode: none`. Implementasi M5a menjalankan kompilasi di dalam worker, yang
hanya tergabung di jaringan internal (Redis, PostgreSQL, S3) tanpa akses internet, dengan shell-escape mati dan input pengguna
selalu di-escape atau lewat allowlist (mathguard). Pemisahan kompilasi ke sandbox tanpa jaringan sama sekali (mis. container
sekali pakai atau bubblewrap) dicatat sebagai penguatan sebelum produksi (M8).

## 5. Batasan

| Hal | Rencana |
|---|---|
| UI render (tombol, status, pratinjau, unduh) & upload aset di admin | M5b |
| Baris "Diajukan untuk…" di halaman judul belum rata tengah sempurna | Dicocokkan dengan template resmi di M6 |
| Logo 169×163 px | Ganti dengan logo resmi beresolusi tinggi lewat admin |
| Image worker ±2–3 GB; build pertama ±30 menit | Image dasar internal di produksi |
| Penghapusan PDF preview kedaluwarsa dari storage | Tugas berkala (M8) |
