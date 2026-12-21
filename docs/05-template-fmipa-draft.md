# Template Draft FMIPA USK 2024 — Laporan TA (S1) Empiris

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-04 |
| Template | `template-library/fakultas-matematika-dan-ilmu-pengetahuan-alam/laporan-ta-empiris.json` (kode `FMIPA-USK-2024-TA-EMPIRIS`, v0.1.0, status `draft`) |
| Sumber | Panduan TA/Tesis FMIPA USK 2024; inventaris di `docs/04-pedoman-fmipa-2024.md` |
| Dibangun oleh | `poc/scripts/build_fmipa_template.py` (provenance tiap rule ada di skrip ini) |

> Semua 85 rule berstatus **`extracted`**: dibaca AI, keputusan konflik dari product owner, **belum diverifikasi** pemilik pedoman. Template **tidak dapat dipublikasikan** (`check-publish` menolak 70 rule wajib), dan setiap halaman PDF diberi penanda kecil "DRAF … BELUM DIVERIFIKASI".

## 1. Yang dikerjakan

| Area | Perubahan |
|---|---|
| Rule registry v0.2 | 35 → 80 rule. Tipe baru `spasi` (kelipatan spasi tunggal Word). Rule baru untuk jarak per elemen, posisi nomor halaman pembuka/isi, jarak footer, kapitalisasi judul, persamaan (rata kiri, menjorok, wajib bernomor), format caption, catatan tabel, lampiran arabic, daftar lampiran, istilah sitasi (`citation.language`, kata sambung), *hanging indent* daftar pustaka, batas abstrak/kata kunci, ukuran halaman judul & pengesahan |
| Template schema | Jenis halaman baru: `title_page`, `approval_page`, `statement`, `list_of_appendices`; `render_as: abstract`. Atribut baru: `title_locked`, `toc_title`, `hide_page_number`, `min_items`, `default_headings`, `requires_metadata`, `params` (teks baku pedoman dengan placeholder `{field}`), `source_ref` |
| Document schema | Metadata diperluas: judul EN, NPM, TTL, gelar, prodi, departemen, pembimbing (nama + NIP), dekan, koordinator prodi, tanggal lulus/sah, kata kunci ID/EN. Tabel punya `note` (sumber/keterangan) |
| Layout pack `basic` v0.2 | Konversi spasi Word (kalibrasi `single_line_em` = 1,15 di `pack.json`), tabel `longtable` (judul kolom berulang), caption tengah/hang, persamaan `fleqn`, daftar isi gaya Lampiran 13, nomor halaman pembuka/isi terpisah, halaman judul & pengesahan & pernyataan, lampiran "Lampiran 1.", APA via `biblatex-apa` |
| Validasi | Error: tingkat judul melebihi batas, persamaan tak bernomor, metadata wajib halaman kosong. Peringatan (tidak memblokir): abstrak > 250 kata, jumlah kata kunci di luar 4–6, judul/caption diakhiri titik, judul bab yang dikunci template diubah |
| Compiler | Pass tambahan otomatis bila LaTeX meminta (maks. 2) |

## 2. Hasil — dokumen contoh DUMMY (22 halaman, 0 warning LaTeX)

Diukur langsung dari PDF (`poc/tests/test_fmipa.py`, 19 test):

| Aturan pedoman | Hlm. | Hasil |
|---|---|---|
| A4; margin kiri 3,5 cm, kanan 3 cm | 50–51 | ✅ diukur dari posisi teks |
| Halaman judul & pengesahan dihitung, nomor tidak dicetak | 45–46 | ✅ |
| Nomor pembuka romawi, tengah bawah | 51 | ✅ (tengah area teks) |
| Nomor isi arab, kanan bawah, footer 2 cm | 51 | ✅ (±0,25 cm) |
| BAB + judul kapital tebal 14 pt; subjudul kapital | 52 | ✅ |
| "Tabel 2.1." di atas, "Gambar 2.1." di bawah, per bab | 54–56 | ✅ |
| Tabel lintas halaman mengulang judul kolom | 56 | ✅ |
| Persamaan rata kiri 1,5 cm, nomor (2.1) di kanan | 58–59 | ✅ |
| Daftar tabel/gambar hanya jika > 2 item | 47 | ✅ |
| Sitasi "(Kim and Lee, 2002)", "Miller et al.", daftar pustaka APA | 53–54, 59 | ✅ |
| "Lampiran 1. Judul" di kiri atas + Daftar Lampiran | 47, 50 | ✅ |

Total test PoC: **112 lulus**.

## 3. Temuan

1. **Istilah sitasi berbeda bahasa dari naskah.** Pedoman memakai "and"/"et al." di naskah berbahasa Indonesia. Opsi `autolang=other` biblatex menyebabkan LaTeX terus meminta pass ulang; solusinya `\DeclareLanguageMapping{indonesian}{english-apa}`.
2. **Nomor halaman "tengah"** berarti tengah area teks (margin kiri ≠ kanan), sama seperti Word.
3. **Tabel di biodata** ikut bernomor dan masuk Daftar Tabel. Format biodata (Lampiran 15) sementara ditulis sebagai paragraf; perlu node tabel tanpa caption (lihat §4).

## 4. Batasan yang masih ada

| Batasan | Rencana |
|---|---|
| Logo USK belum ada → kotak placeholder di halaman judul | Butuh file logo resmi (hitam) |
| Kalibrasi spasi (K11) belum dicocokkan dengan TA yang sudah disahkan | Butuh 2–3 golden document |
| Tabel tanpa caption (biodata, rincian biaya) belum didukung | Tambah atribut `numbered: false` pada tabel |
| Jarak "dimulai 2 spasi dari margin atas" untuk ABSTRAK/KATA PENGANTAR, dan "3 spasi dari ABSTRAK" | DEFAULT PACK; jadikan rule bila diverifikasi |
| Kapitalisasi subsubjudul (*sentence case*) belum divalidasi | Peringatan heuristik di M6 |
| Varian lain (proposal, studi literatur, tesis) | Template version terpisah, berbagi rule (ADR-005) |

## 5. Keputusan yang masih terbuka

1. Prodi pilot.
2. Verifikasi K1–K13 oleh koordinator TA prodi pilot (agar status rule bisa naik ke `approved`).
3. Logo USK dan contoh TA yang sudah disahkan.
4. Apakah PDF pedoman di folder `template/` boleh di-commit.
