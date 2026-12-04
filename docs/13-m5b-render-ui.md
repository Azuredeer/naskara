# Laporan M5b — UI Render & Aset Institusi

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Panel PDF di editor, halaman aset institusi, upload PDF pedoman, mode render untuk dev/e2e |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| Panel **PDF** (editor) | **Buat pratinjau PDF** / **Ekspor PDF**. Perubahan terakhir disimpan dulu (flush autosave), status job dipantau tiap 2 detik (*Mengantre / Sedang dibuat / Selesai / Gagal* + pesan error), jumlah halaman, **Buka PDF** (viewer dalam dialog besar), **Unduh**, dan riwayat render (revisi, jenis, waktu) |
| Dokumen belum lengkap | Alih-alih error umum: daftar hal yang kurang (pesan untuk mahasiswa) + tombol **Buka panel Kelengkapan** |
| `/admin/assets` | Daftar logo per scope (pratinjau gambar, ukuran, tanggal) dan upload/ganti logo untuk scope yang menjadi wewenang admin |
| Pedoman → Info | **Lihat PDF** dan unggah/ganti PDF pedoman |
| `RENDER_MODE` (API) | `celery` (Docker/produksi), `background` (render di proses API setelah respons; dev & e2e tanpa Redis), `inline` (pytest) |
| Cache HTTP | Respons JSON API diberi `Cache-Control: no-store` dan klien web memakai `cache: "no-store"`: data pribadi/terkini tidak disajikan dari cache browser |

## 2. Pengujian

| Lapisan | Hasil |
|---|---|
| E2E (Playwright, `E2E_RENDER=1`) | **15 skenario lulus** (6 admin, 6 editor, 3 baru) |
| API | Test baru: header `no-store`; test render memakai mode `inline` |

Skenario baru:
1. Admin mengunggah logo fakultas (pratinjau tampil) dan PDF pedoman (tautan **Lihat PDF** muncul).
2. Dokumen belum lengkap → pesan "Dokumen belum lengkap untuk dibuat PDF" → membuka panel Kelengkapan.
3. Dokumen lengkap → pratinjau **Selesai** (render sungguhan dengan TeX Live) → PDF tampil di viewer (`application/pdf`, diawali `%PDF`) → unduh `.pdf` → **Ekspor** tanpa perubahan langsung selesai memakai hasil yang sama.

Di CI (tanpa TeX Live) skenario 3 dilewati; render di Docker sudah dibuktikan smoke test M5a.

## 3. Catatan

| Hal | Keterangan |
|---|---|
| Viewer PDF | Memakai viewer bawaan browser (iframe); tidak perlu pustaka tambahan |
| Navigasi error ke node | `error_node_id` sudah tersedia dari API; menyorot node di editor menyusul (M6) |
| Penghapusan PDF preview kedaluwarsa dari storage | Tugas berkala (M8) |
