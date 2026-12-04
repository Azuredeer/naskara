# Laporan PoC M1 — JSON → LaTeX → PDF

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-04 |
| Lingkungan | Windows 10, Python 3.11.6, TeX Live 2023 (LuaHBTeX 1.17.0, XeTeX 0.999995, Biber 2.19) |
| Kode | `poc/`, `packages/schemas/`, `fixtures/dummy/` |

> Semua nilai format yang dipakai adalah **DUMMY**. Tidak ada aturan USK yang ditetapkan oleh PoC ini.

## 1. Ringkasan hasil

| Yang dibuktikan (PRD §17 "Tugas pertama") | Hasil | Bukti |
|---|---|---|
| Satu template LaTeX menghasilkan PDF dengan struktur akademik dasar | ✅ | Sampul, abstrak, daftar isi/gambar/tabel, bab, subbab, lampiran, daftar pustaka — `test_structure_and_labels_follow_config` |
| JSON terstruktur dikonversi **deterministik** ke LaTeX | ✅ | `.tex` byte-identik + golden snapshot (`test_deterministic`, `test_snapshot`) |
| PDF reproducible | ✅ (LuaLaTeX) | PDF byte-identik antar render (`test_pdf_is_byte_identical_across_renders`) |
| Tabel, gambar, heading, daftar isi, referensi dirender | ✅ | Penomoran, caption, cross-ref, sitasi, bibliografi — uji end-to-end |
| Aturan diubah lewat konfigurasi **tanpa mengubah kode generator** | ✅ | `test_config_change_needs_no_code_change`: hash kode sama, dua config → PDF berbeda (kertas, margin, font, spasi, caption, penomoran, gaya sitasi, posisi nomor halaman) |
| Mengubah satu rule hanya mengubah satu pengaturan | ✅ | `test_changing_single_rule_changes_only_that_setting` |
| Template DUMMY / tanpa provenance tidak bisa dipublikasikan | ✅ | `test_publish.py` (6 test) |
| Input berbahaya tidak bisa menjalankan perintah LaTeX | ✅ | Escaping (fuzz 500 kasus), allowlist persamaan (24 payload ditolak), teks injeksi tampil literal di PDF |

**Test:** 93 lulus (80 cepat + 13 end-to-end LaTeX). Render A dan B: 0 warning LaTeX.

Pengukuran langsung dari PDF (bukan hanya dari `.tex`):
- Ukuran kertas A4 vs Letter sesuai config (toleransi 0,5 pt).
- Margin kiri hasil ukur posisi karakter = config (toleransi 1,5 pt); margin kanan tidak dilanggar.
- Font tertanam sesuai config (TeX Gyre Termes vs Pagella).

## 2. Perbandingan engine (ADR-007)

Dokumen fixture 10 halaman, dua template, render hangat (cache font sudah ada):

| | LuaLaTeX | XeLaTeX |
|---|---|---|
| Waktu total (4 langkah: tex, biber, tex, tex) | **40–48 detik** | 56–63 detik |
| Render pertama (bangun cache font) | ~136 detik | — |
| Warning | 0 | 0 |
| PDF byte-identik antar render | **Ya** (trailer ID dari hash konten) | Belum (perlu cara lain untuk /ID) |
| Risiko keamanan khusus | `\directlua` — sudah tertutup: teks di-escape, persamaan pakai allowlist | — |

**Rekomendasi: LuaLaTeX** sebagai engine utama. Cache font (`luaotfload`) wajib dibangun saat build image Docker, bukan saat render pertama.

## 3. Temuan & keputusan selama PoC

1. **biblatex tidak punya modul bahasa Indonesia.** Diatasi dengan `indonesian.lbx` di layout pack (mewarisi English, menimpa "dan", "dkk.", "diakses", dst.). Istilah final menunggu pedoman → kandidat rule baru.
2. **Rentang nilai panjang harus sadar satuan.** Bug ditemukan oleh test (35 mm ditolak karena dibandingkan dengan batas dalam cm). Registry kini punya `range_unit`, validator mengonversi satuan.
3. **Rule baru ditambahkan ke registry** karena dibutuhkan saat render: `caption.label_separator`, `paragraph.indent_after_heading`, `heading.appendix.label_prefix`. Total 35 rule.
4. **Penomoran dihitung LaTeX, bukan IR Python.** Desain §6.2 menyebut IR menghitung nomor. Di PoC, IR hanya memberi label stabil (`fig:<id>`), dan counter LaTeX yang menomori. Ini lebih andal untuk PDF, tetapi editor tidak bisa menampilkan "Gambar 2.1" tanpa perhitungan terpisah. **Perlu diputuskan di M4** (lihat §5).
5. **Font matematika harus mengikuti font teks.** Tanpa `unicode-math`, rumus memakai Computer Modern dan tampak tidak serasi. Registry font kini memetakan font teks → font matematika.
6. **PDF /ID bergantung pada path direktori sementara**, sehingga PDF tidak reproducible. Diperbaiki dengan trailer ID dari hash konten (LuaTeX). Penting untuk cache render (desain §6.7).
7. **Error mapping** sekarang mengenali error dari file mana pun (`file:line:`), tetapi detail teknis hanya masuk log internal. Pengguna hanya melihat kode + pesan umum.

## 4. Batasan yang diketahui

| Area | Batasan | Rencana |
|---|---|---|
| Keamanan | Tidak ada isolasi container, batas CPU/memori, atau network none di PoC (Windows, tanpa Docker). Yang aktif: no shell escape, `openin_any/openout_any=p`, timeout, batas halaman, engine allowlist | M5: renderer di Docker (non-root, read-only FS, `network_mode: none`, cgroup limits) |
| Performa | ~40 detik per render terlalu lambat untuk preview interaktif | M5: lewati pass yang tidak perlu (cek `.aux`), format file pra-kompilasi, cache berbasis `cache_key`, mode preview satu pass |
| Tabel | `rowspan > 1` belum didukung (schema membatasi ke 1); `colspan` memakai kolom rata kiri; lebar kolom sama rata | M6 |
| Persamaan | Tidak ada environment (matriks, `aligned`, `cases`) karena `\begin`/`\end`/`&`/`\\` ditolak | M6: tambah node/attr terstruktur untuk persamaan multi-baris, bukan membuka allowlist |
| Gambar | Hanya cek magic bytes + ukuran; belum re-encode/strip metadata | M5: re-encode dengan Pillow |
| URL referensi | Pola melarang `%` dan `#` agar aman di `.bib` | M6: escaping URL khusus biblatex |
| Spasi baris | `\setstretch{1.5}` di LaTeX **tidak sama** dengan "spasi 1,5" di Word | Kalibrasi terhadap golden document (M7) sebelum template pilot dipublikasikan |
| Default pack | Pilihan desain yang belum ada di registry: tebal/jarak judul, desain sampul, gaya garis tabel, gaya kutipan & daftar, istilah bibliografi | Menjadi rule registry setelah pedoman prodi pilot tersedia |
| Binding template | PoC tidak memeriksa `template_version_id` dokumen (sengaja, agar satu dokumen bisa dirender dengan A dan B) | M4: wajib dicocokkan |

## 5. Keputusan yang diminta dari product owner

1. **Setujui LuaLaTeX** sebagai engine utama (ADR-007)?
2. **Penomoran untuk editor (temuan 4):** apakah editor perlu menampilkan nomor gambar/tabel/bab secara langsung? Jika ya, IR Python harus menghitung nomor dengan aturan yang sama dengan layout pack (dan dites agar selalu cocok dengan PDF).
3. **Docker:** isolasi compiler yang sebenarnya butuh Docker. Apakah Docker Desktop akan dipasang sebelum M2?
4. Lanjut ke **M2 (Foundation)**, atau tunggu pedoman resmi untuk mengisi registry terlebih dahulu?

## 6. Exit criteria M1 (Roadmap)

- [x] PDF contoh dapat dihasilkan konsisten — deterministik di level `.tex` dan PDF.
- [x] Daftar batasan teknis terdokumentasi — §4.
