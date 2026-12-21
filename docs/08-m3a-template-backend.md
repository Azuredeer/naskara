# Laporan M3a — Template Management (backend)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-04 |
| Lingkup | Migrasi 0004–0005, `packages/core`, API pedoman & template, alur kerja, seed FMIPA. UI admin = M3b |
| Keputusan PO | Verifikasi aturan cukup berdasarkan peran; upload PDF pedoman ditunda ke M5; review setelah backend |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| `packages/core` (`uskcore`) | Validasi snapshot template (schema + registry + layout pack), `publish_blockers` (ADR-004), `resolve` inheritance (ADR-005, fungsi murni), `content_hash` kanonik. Akan dipakai juga oleh renderer di M5 |
| Migrasi 0004 | `guidelines`, `guideline_rules` (C8: verified/approved wajib berpelaku & bernilai), `guideline_issues`, `institution_assets` |
| Migrasi 0005 | `templates`, `template_versions`, `template_version_rules` (C11), `template_version_extends`, `template_approvals`, ditambah trigger C1 (isi versi non-draft beku), C2 (aturan & induk hanya diubah saat draft), dan C9 (pembuat tidak boleh me-review/menerbitkan) |
| Modul `guidelines` | Pedoman, aturan + provenance, keputusan `verify/approve/reject/deprecate`, isu pedoman. Mengubah nilai/sumber aturan otomatis mengembalikan status ke `extracted` |
| Modul `templates` | Buat/impor/versi baru; ubah struktur, aturan, dan induk (draft); `check`; submit → review → publish → archive; snapshot published untuk mahasiswa |
| Seed `seed-fmipa` | Pedoman FMIPA-USK-2024 (85 aturan `extracted` dengan halaman & kutipan), isu K1–K13 (`provisional`, keputusan PO), template draft Laporan TA Empiris |

## 2. Prinsip yang dijaga

1. **Tidak ada nilai tanpa sumber.** Pada template non-dummy, nilai hanya bisa diisi dengan menaut aturan pedoman. DB menolak baris berstatus `approved` tanpa tautan.
2. **Interpretasi hanya di tingkat pedoman.** Nilai template mengikuti aturan pedoman yang ditautnya. Kalau aturan itu dikoreksi, semua draft ikut tersinkron dan statusnya kembali `extracted` sampai diverifikasi ulang.
3. **Versi terbit benar-benar beku.** Update atau delete langsung lewat SQL ditolak trigger. Yang boleh hanya `published → archived`. Snapshot dan `content_hash` tidak berubah walau versi diarsipkan.
4. **Perubahan saat review terdeteksi.** Kalau aturan pedoman berubah setelah versi diajukan, publish ditolak dengan pesan "berubah sejak versi diajukan".
5. **Scope.** Approver FMIPA tidak bisa me-review template tingkat universitas. Pedoman fakultas lain tidak bisa ditautkan.

## 3. Hasil pengujian

- **API: 72 test lulus** terhadap PostgreSQL 16 (37 test baru untuk pedoman & template, plus 35 test M2).
- **`packages/core`: 23 test lulus.**
- Bukti penting:
  - **Export = file sumber.** Seed → DB → `GET .../snapshot` menghasilkan JSON **identik** dengan `template-library/fakultas-matematika-dan-ilmu-pengetahuan-alam/laporan-ta-empiris.json`. Provenance tidak hilang di database.
  - **Alur penuh:** 85 aturan di-approve → submit → review → publish. Snapshot berstatus `published`, `content_hash` cocok, dan muncul di daftar template mahasiswa.
  - **Draft FMIPA sekarang:** dapat dirender, tetapi **tidak dapat diterbitkan** (semua aturan masih `extracted`).
  - **Inheritance:** base FMIPA diterbitkan, lalu template turunan mewarisinya. Override tanpa alasan ditolak; dengan alasan diterima dan tercatat di `resolution_trace_json`.
  - **Trigger:** 7 bentuk perubahan langsung pada versi published ditolak DB; draft tidak bisa langsung loncat ke `published`.
- Migrasi diuji naik → turun → naik; `alembic check` bersih.

## 4. Catatan & batasan

| Hal | Keterangan |
|---|---|
| Template DUMMY tidak pernah bisa terbit | Konsisten dengan PoC & ADR-004: aturannya berstatus `dummy`, bukan `approved`. Untuk uji coba alur terbit, gunakan aturan pedoman yang di-approve |
| Layout pack | Masih dibaca dari `poc/layout_packs`; dipindah ke `services/renderer` di M5 |
| `poc/awpoc` | Tidak diubah. Logika validasi kini ada dua salinan (PoC & `uskcore`); PoC akan pensiun saat renderer M5 memakai `uskcore` |
| Upload PDF pedoman & logo (`institution_assets`) | Tabel sudah ada; upload menunggu object storage M5 |
| Docker | Dockerfile API kini memakai root repo sebagai build context. **Belum diuji** (Docker belum terpasang) |

## 5. Berikutnya (M3b)

Halaman admin di web:
- pedoman: tabel aturan dengan kutipan dan halaman, tombol verifikasi/approve/tolak, daftar isu;
- template: daftar versi, aturan dengan sumber, struktur, panel syarat terbit, tombol alur kerja;
- kelola organisasi dan peran pengguna.
