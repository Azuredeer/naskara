# Panduan menjalankan Naskara

Panduan ini untuk admin atau pengembang yang menjalankan Naskara di laptop (development) atau di server kampus
(produksi). Semua perintah dijalankan dari folder utama repositori kecuali disebut lain.

## 1. Yang perlu disiapkan

| Kebutuhan | Keterangan |
|---|---|
| Docker Desktop (Windows/macOS) atau Docker Engine + Compose v2 (Linux) | Menjalankan database, penyimpanan berkas, API, dan worker render LaTeX |
| Node.js 22 LTS + npm | Menjalankan web (Next.js) saat development |
| Git | Mengambil kode |
| RAM 8 GB, disk kosong 15 GB | Image worker berisi TeX Live, ukurannya besar |

Python tidak wajib dipasang di laptop: API dan worker berjalan di dalam Docker. Python 3.11 hanya perlu bila ingin
menjalankan tes API tanpa Docker (lihat bagian 7).

## 2. Menjalankan pertama kali (development)

```bash
# 1) layanan latar: database, redis, penyimpanan S3, API, worker render
docker compose up -d --build

# 2) buat tabel database (ulangi setiap kali ada pembaruan kode)
docker compose run --rm api alembic upgrade head

# 3) isi data awal: universitas & fakultas, pedoman + template FMIPA, FKP, FH, dan FT, logo USK
docker compose run --rm api python -m app.cli seed-org
docker compose run --rm api python -m app.cli seed-fmipa
docker compose run --rm api python -m app.cli seed-fkp
docker compose run --rm api python -m app.cli seed-fh
docker compose run --rm api python -m app.cli seed-ft
docker compose run --rm api python -m app.cli seed-fkg
docker compose run --rm api python -m app.cli seed-fp
docker compose run --rm api python -m app.cli seed-assets

# 4) akun super admin pertama (password ditanya)
docker compose run --rm -it api python -m app.cli create-superadmin --email admin@contoh.ac.id --name "Admin"

# 5) web
cd apps/web
npm install
npm run dev
```

Buka:

- Aplikasi: http://localhost:3000
- Dokumentasi API: http://localhost:8000/api/docs
- Verifikasi PDF publik: http://localhost:3000/verifikasi

Build pertama memakan waktu lama (20 sampai 40 menit) karena worker mengunduh TeX Live. Build berikutnya jauh lebih cepat.

### Menghentikan dan menyalakan lagi

```bash
docker compose stop          # hentikan, data tetap ada
docker compose start         # nyalakan lagi
docker compose down          # hapus kontainer, data tetap ada (volume)
docker compose down -v       # HAPUS SEMUA DATA development
```

### Setelah menarik kode baru

```bash
git pull
docker compose up -d --build api worker
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.cli security-migrate
cd apps/web && npm install && npm run dev
```

## 3. Masuk dan mendaftar dengan Google

Tanpa pengaturan ini tombol Google tidak tampil, dan pengguna tetap bisa mendaftar dengan email dan password.

**Cara termudah (tanpa mengedit server):** masuk sebagai super admin → **Admin → Pengaturan → Masuk & daftar dengan
Google**. Halaman itu menampilkan langkah di Google Cloud Console beserta alamat *JavaScript origin* dan *redirect
URI* yang tinggal disalin. Tempel Client ID dan Client secret, tekan **Aktifkan**: tombol Google langsung tampil di
halaman Masuk dan Daftar, tanpa restart. Secret disimpan terenkripsi di database dan tidak pernah ditampilkan lagi;
nilai di halaman ini menggantikan `GOOGLE_CLIENT_ID`/`SECRET` di `.env`.

Alternatif lewat berkas lingkungan:

1. Buka https://console.cloud.google.com, buat project (mis. "Naskara").
2. **APIs & Services → OAuth consent screen**: pilih *External*, isi nama aplikasi "Naskara", email dukungan, dan
   domain. Scope yang dipakai hanya `openid`, `email`, `profile`.
3. **APIs & Services → Credentials → Create credentials → OAuth client ID**, tipe *Web application*.
4. Isi **Authorized redirect URIs**:
   - development: `http://localhost:3000/api/v1/auth/google/callback`
   - produksi: `https://<domain-anda>/api/v1/auth/google/callback`
5. Salin *Client ID* dan *Client secret*:
   - development: buat berkas `.env` di folder utama repositori:
     ```
     GOOGLE_CLIENT_ID=xxxxxxxx.apps.googleusercontent.com
     GOOGLE_CLIENT_SECRET=xxxxxxxx
     ```
     lalu `docker compose up -d api`
   - produksi: isi dua baris yang sama di `deploy/.env`, lalu `./scripts/deploy.sh`.

Yang terjadi bagi pengguna:

- **Daftar dengan Google** di halaman Daftar membuat akun mahasiswa baru tanpa password.
- Bila email Google sama dengan akun yang sudah ada, akun itu otomatis tertaut.
- Pengguna yang sudah punya akun bisa membuka **Akun → Masuk dengan Google → Hubungkan** walaupun alamat email
  Google-nya berbeda (mis. akun email kampus dihubungkan ke Gmail pribadi). Tautan bisa dilepas lagi asalkan akun
  punya password.
- Bila server membatasi domain email (`ALLOWED_EMAIL_DOMAINS`), pendaftaran lewat Google juga dibatasi.

## 4. Keamanan dokumen (enkripsi dan blockchain)

Semua berjalan otomatis. Admin hanya perlu menyimpan dua kunci dengan aman.

| Lapisan | Cara kerja | Yang dilindungi |
|---|---|---|
| Enkripsi AES-256-GCM | Isi dokumen dan setiap revisinya dienkripsi sebelum masuk database | Backup atau database yang bocor tidak bisa dibaca tanpa kunci |
| Buku besar berantai (blockchain privat) | Setiap revisi dan setiap PDF draf/final dicatat sidik jarinya (SHA-256), disambung ke catatan sebelumnya dan ditandatangani Ed25519. Database menolak mengubah atau menghapus catatan | Perubahan diam-diam pada naskah atau riwayat langsung terdeteksi |
| Cap waktu Bitcoin (OpenTimestamps) | Setiap jam, hash catatan teratas dikirim ke kalender OpenTimestamps yang menuliskannya ke blockchain Bitcoin. Gratis, tanpa dompet atau koin | Bukti waktu yang tidak bergantung pada server Naskara, bahkan bila server diganti |

Isi naskah **tidak pernah** dikirim ke blockchain. Yang dikirim hanya hash 32 byte.

Bagi pengguna:

- Mahasiswa: editor → **Riwayat** → **Periksa keaslian** menampilkan status enkripsi, jumlah revisi dan PDF
  tercatat, dan cap Bitcoin terakhir beserta berkas bukti (`.json` + `.ots`).
- Pembimbing, penguji, staf prodi: buka `/verifikasi`, unggah PDF yang diterima. Hasilnya *Asli* bila PDF persis
  sama dengan yang dibuat Naskara, beserta judul dan waktu pembuatannya. Tidak perlu akun.
- Pemeriksaan mandiri: unggah berkas `naskara-blok-N.json` dan `naskara-blok-N.json.ots` di
  https://opentimestamps.org. Kunci publik penanda tangan ada di `/api/v1/ledger/public-key`.

### Kunci

Di development, kunci dibuat otomatis dari nilai tetap (jangan dipakai untuk data sungguhan).

Di produksi, `deploy/scripts/init.sh` membuat `DOCUMENT_ENCRYPTION_KEYS` dan `LEDGER_SIGNING_KEY` acak di
`deploy/.env`. Untuk membuat manual:

```bash
docker compose run --rm api python -m app.cli generate-keys
```

> **Penting:** cadangkan isi `DOCUMENT_ENCRYPTION_KEYS` di tempat terpisah dari backup database (mis. pengelola
> password kampus). Kunci hilang berarti dokumen tidak bisa dibuka lagi, termasuk dari backup.

Rotasi kunci enkripsi: tambahkan kunci baru di depan, pisahkan dengan koma
(`DOCUMENT_ENCRYPTION_KEYS=baru,lama`), deploy, lalu jalankan `security-migrate`. Setelah selesai, kunci lama boleh
dihapus.

### Perintah admin

```bash
docker compose run --rm api python -m app.cli security-migrate  # enkripsi data lama + catat riwayat lama (aman diulang)
docker compose run --rm api python -m app.cli ledger-verify     # periksa seluruh rantai; keluar 1 bila rusak
docker compose run --rm api python -m app.cli ledger-anchor     # cap ke Bitcoin sekarang, tanpa menunggu jadwal
```

Status juga tersedia di `GET /api/v1/ledger/status` (jumlah catatan, cap terakhir, galat terakhir) dan
`GET /api/v1/admin/ledger/verify` untuk super admin.

Cap waktu butuh akses keluar HTTPS dari kontainer API. Tanpa internet, aplikasi tetap berjalan normal. Catatan
menunggu dan dicap saat koneksi kembali.

## 5. Pedoman dan template baru

Nama mengikuti format:

- Pedoman: `[Fakultas] - [Universitas]`, mis. *Fakultas Kelautan dan Perikanan - Universitas Syiah Kuala*
- Template: `[Jenis dokumen] — [Fakultas] - [Universitas]`, mis.
  *Laporan Tugas Akhir (S1) — Fakultas Matematika dan Ilmu Pengetahuan Alam - Universitas Syiah Kuala*

Alur untuk fakultas baru:

1. **Admin → Organisasi**: pastikan fakultas dan prodinya ada (FKP sudah dibuat oleh migrasi 0015).
2. **Admin → Pedoman → Pedoman baru**: pilih cakupan fakultas, unggah PDF pedoman, isi judul sesuai format.
3. Ikuti panel **Menambah template baru** di halaman **Admin → Template** (juga tampil di setiap pedoman). Panel itu
   menunjukkan lima langkah beserta progresnya dan satu tombol biru menuju langkah berikutnya:
   1. Unggah peraturan (PDF) · 2. Catat aturan format (x/70 aturan wajib) · 3. Buat template ·
   4. Verifikasi aturan oleh approver · 5. Tinjau & terbitkan.
   Di tab **Aturan** pedoman, approver dapat menekan **Setujui semua** untuk menyetujui semua aturan yang belum
   disetujui dalam satu langkah. Aturan yang kutipannya tidak ditemukan di PDF dilewati dan harus diperiksa satu per
   satu; setiap aturan tetap tercatat sendiri di log audit.
4. Setelah terbit, template muncul di katalog mahasiswa: halaman katalog menampilkan folder per fakultas, dan folder
   berisi semua prodi fakultas itu beserta template Tugas Akhirnya (template prodi bila ada, selain itu template umum
   fakultas).

Detail teknis alat penyusunan: `docs/23-template-from-regulations.md`.

### Template FKP (Fakultas Kelautan dan Perikanan)

`python -m app.cli seed-org` menambahkan empat prodi FKP: Budidaya Perairan, Ilmu Kelautan, Pemanfaatan Sumberdaya
Perikanan, dan Teknologi Industri Hasil Perikanan. `python -m app.cli seed-fkp` lalu mengisi pedoman **FKP-USK**
(memakai PDF yang sudah diunggah admin bila ada) dengan 83 aturan dari *Panduan Penulisan Tugas Akhir FKP USK 2024*
(Keputusan Rektor No. 4126/UN11/KPT/2024), masing-masing dengan halaman dan kutipan yang langsung diperiksa ke PDF,
6 isu (FKP-I1–I6), serta **satu template fakultas per jenis dokumen** karena keempat prodi memakai pedoman yang sama:
*Template Tugas Akhir* (laporan akhir dan proposal; keduanya bernama sama, dibedakan oleh jenis dokumen); nama prodi diambil dari data dokumen.

Buku Panduan Penulisan Skripsi Prodi Budidaya Perairan (Juni 2023) lebih lama dan berbeda di beberapa aturan (spasi
2, alinea menjorok, abstrak 300-500 kata, halaman Ucapan Terimakasih). Template tetap mengikuti pedoman 2024;
perbedaannya dicatat di isu FKP-I6.

Template disimpan per fakultas di `template-library/<nama-fakultas>/`, mis.
`template-library/fakultas-kelautan-dan-perikanan/skripsi.json`. Sumber template FKP adalah satu skrip:
`poc/scripts/build_fkp_template.py` (jalankan ulang bila nilai diubah). Semua aturan mula-mula berstatus *extracted*:
approver FKP memverifikasi aturan dan memutuskan isu, lalu tiap template diajukan, disetujui, dan diterbitkan.

### Template FH (Fakultas Hukum)

`python -m app.cli seed-org` menambahkan Fakultas Hukum dengan prodi **Ilmu Hukum** (S1, Sarjana Hukum).
`python -m app.cli seed-fh` lalu mengisi pedoman **FH-USK** dari *Panduan Tugas Akhir Program Studi Hukum Fakultas
Hukum USK Tahun 2018-2023* (Keputusan Dekan, Juli 2018; 93 hlm.) dengan 82 aturan, masing-masing dengan halaman PDF
dan kutipan yang sudah dicocokkan ke PDF, 8 isu (FH-I1–I8), empat template draf di cakupan prodi Ilmu Hukum, dan
template umum FH (Tugas Akhir, laporan akhir dan proposal) untuk prodi lain:

| Template | Isi |
|---|---|
| Template Tugas Akhir - Ilmu Hukum (skripsi) | BAB I Pendahuluan, II Kerangka Pemikiran, III Hasil Penelitian dan Pembahasan, IV Penutup |
| Template Tugas Akhir (Memorandum Hukum) - Ilmu Hukum | Pendahuluan, Pemeriksaan Dokumen, Pendapat Hukum, Penutup |
| Template Tugas Akhir (Studi Kasus) - Ilmu Hukum | Pendahuluan, Ringkasan Putusan, Pertimbangan Hukum dan Analisis Putusan, Penutup |
| Template Tugas Akhir - Ilmu Hukum (Usulan Penelitian Skripsi, jenis proposal) | Model I Yuridis Normatif: butir B–F dipetakan ke BAB I–V |
| Template Tugas Akhir - Fakultas Hukum (umum; laporan akhir dan proposal) | sama dengan skripsi dan Usulan Penelitian, cakupan fakultas |

Sumbernya satu skrip: `poc/scripts/build_fh_template.py`. PDF pedoman tidak disimpan di repo: unggah lewat
**Admin → Pedoman → FH-USK** (sebelum atau sesudah seed), lalu kutipan diperiksa otomatis.

Perlu diputuskan pemilik pedoman sebelum template diterbitkan:

- **FH-I1**: pedoman ini untuk Tahun Akademik 2018-2023. Pastikan masih berlaku atau minta versi terbaru ke fakultas.
- **FH-I2–I4**: sejak layout pack `basic` 0.3.0 rujukan tercetak sebagai catatan kaki (Turabian, Ibid./Op.cit./
  Loc.cit.), sub bab bernomor A./1./a., nomor halaman awal bab dan halaman bertajuk bagian akhir di tengah bawah, dan
  daftar pustaka berjarak dua spasi antarsumber. Yang tersisa: "BAB I" tanpa titik dan urutan unsur entri rujukan
  yang perlu dicocokkan dengan contoh pedoman.
- **FH-I5–I8**: hal yang tidak diatur atau saling bertentangan di dalam pedoman (lihat catatan tiap aturan).

### Template FT (Fakultas Teknik)

Fakultas Teknik belum punya panduan tugas akhir tingkat fakultas; prodi menerbitkan panduannya sendiri.
`python -m app.cli seed-org` menambahkan Fakultas Teknik dengan 17 prodi (14 S1 dan 3 D3; empat di antaranya punya
panduan sendiri), dan
`python -m app.cli seed-ft` mengisi lima pedoman: satu per prodi berpanduan dan satu pedoman umum. Template FT
hanya satu per jenis dokumen (Tugas Akhir D3/S1, Proposal, Tugas Akhir Magister), cakupan fakultas. Perbedaan
prodi dipilih mahasiswa di **Data dokumen → Format** (lihat "Pilihan format dokumen" di bawah):

| Pedoman | Sumber | Dipakai sebagai |
|---|---|---|
| FT-USK | aturan paling umum (dasar: pedoman Teknik Komputer) | aturan bawaan template FT |
| FT-USK-TI | Panduan Tugas Akhir Prodi Teknik Industri v2.0 (April 2020) | Format prodi "Teknik Industri" |
| FT-USK-TK | Buku Pedoman Penulisan Tugas Akhir Prodi Teknik Komputer v1.0 (2018) | Format prodi "Umum / Teknik Komputer" |
| FT-USK-TM | Buku Panduan Penulisan Proposal TA dan TA Prodi Teknik Mesin (September 2020) | Format prodi "Teknik Mesin" |
| FT-USK-D3TL | Panduan Penulisan Laporan TA D3 Teknik Listrik v2 (Februari 2022) | Format prodi "D3 Teknik Listrik" |

Perbedaan utama antarprodi:

| | Teknik Industri 2020 | Teknik Komputer 2018 | Teknik Mesin 2020 | D3 Teknik Listrik 2022 |
|---|---|---|---|---|
| Margin atas/kiri/kanan/bawah | 3/4/3/3 cm | 3/4/3/3 cm | 4/4/3/3 cm (5 cm di halaman bab) | 3/4/3/3 cm |
| Nomor halaman isi | tengah bawah | tidak diatur (usulan tengah bawah) | kanan atas | tidak diatur |
| Judul bab | "BAB 2" + Huruf Awal Kapital, 16 pt | "BAB 1" kapital, 14 pt | "BAB I" kapital | "BAB 1" kapital, 14 pt |
| Alinea | menjorok 1 cm, kecuali alinea pertama | menjorok, jarak 12 pt antaralinea | menjorok 7 ketukan | sama dengan Teknik Komputer |
| Rujukan | APA | IEEE | nomor [1] urut kemunculan | Harvard |
| Abstrak | Indonesia + Inggris, min. 5 kata kunci | Indonesia + Inggris, 5 kata kunci | satu alinea, maks. 300 kata | tidak ada |
| Lampiran | tidak diatur | LAMPIRAN A, B, ... | Lampiran A/B/C per kelompok | LAMPIRAN A, B, ... |

Format bawaan memakai aturan Teknik Komputer karena paling sering sama dengan prodi lain (teksnya dipakai ulang
pedoman D3 Teknik Listrik 2022; margin dan spasinya sama dengan Teknik Industri). Prodi FT tanpa panduan sendiri
memakai format bawaan. Pilihan "Gaya rujukan" (APA, IEEE, Harvard) diterapkan sesudah format prodi. Nama prodi pada sampul,
pengesahan, dan pernyataan diambil dari data dokumen. Sumbernya satu skrip: `poc/scripts/build_ft_template.py`.
Unggah PDF panduan tiap prodi lewat **Admin → Pedoman → FT-USK-…** (PDF Teknik Komputer juga untuk FT-USK).

### Template FKG (Fakultas Kedokteran Gigi)

Sumber: Buku Panduan Penulisan Karya Ilmiah Program Studi Pendidikan Dokter Gigi FKG USK, revisi Januari 2026
(Tahun Akademik 2026-2027, 89 halaman; halaman PDF = halaman tercetak + 8). `python -m app.cli seed-org` menambahkan
Fakultas Kedokteran Gigi dengan prodi Pendidikan Dokter Gigi, dan `python -m app.cli seed-fkg` mengisi pedoman
FKG-USK (86 aturan, 6 isu) serta dua template umum fakultas bernama Template Tugas Akhir (laporan akhir dan proposal).
Naskah Seminar Hasil memakai Template Tugas Akhir karena formatnya sama.

Ringkasan aturan: A4, margin 3/4/3/3 cm, Times New Roman 12 pt, 1,5 spasi, alinea tanpa indentasi, "BAB 1" kapital
tebal 12 pt di tengah, sub bab sampai tiga derajat (1.1.2.1), nomor halaman awal Romawi kecil di tengah bawah,
halaman isi kanan atas, halaman pertama tiap bab tengah bawah, rujukan Vancouver (bernomor), abstrak maksimal 250
kata dengan maksimal 5 kata kunci. Bagian awal: Persetujuan (Pembimbing I/II, diketahui Dekan), Pengesahan (Dewan
Penguji), Pernyataan Orisinalitas, Kata Pengantar, Pernyataan Persetujuan Publikasi, Abstrak/Abstract.

Isu yang perlu diputuskan pemilik pedoman:

- **FKG-I1**: jarak yang tidak diatur tegas (antarparagraf, setelah sub bab, label keterangan).
- **FKG-I2**: belum dapat dibentuk layout pack: teks kaki "Universitas Syiah Kuala" (Arial 10 pt tebal) dari Abstrak
  sampai Daftar Pustaka, judul lampiran di sudut kanan bawah, nomor halaman isi 1,5 cm dari tepi atas.
- **FKG-I3**: Vancouver dicetak sebagai sitasi bernomor bawaan (nomor dalam kurung siku); pedoman menaruh nomor
  setelah titik.
- **FKG-I4**: judul tabel rata kiri dan judul gambar di tengah; layout pack memakai satu aturan untuk keduanya.
- **FKG-I5**: halaman sampul (diameter logo 5 cm vs 2,5 cm, urutan logo dan nama universitas, ukuran huruf).
- **FKG-I6**: urutan bagian awal di teks berbeda dari contoh Daftar Isi; identitas di atas abstrak, Daftar Persamaan,
  dan kertas pembatas bab belum didukung.

### Template FP (Fakultas Pertanian)

Sumber: Panduan Penulisan Tugas Akhir Program Diploma, Sarjana, dan Magister Fakultas Pertanian USK (2021, 56 halaman;
halaman PDF = halaman tercetak + 10). `python -m app.cli seed-org` menambahkan Fakultas Pertanian (prodinya ditambahkan
admin lewat menu Organisasi), dan `python -m app.cli seed-fp` mengisi pedoman FP-USK (84 aturan, 6 isu) serta dua
template: **Template Tugas Akhir** (Diploma/Sarjana) dan **Template Tugas Akhir Magister**.

Ringkasan aturan: A4, margin 3/2,5/3/2,5 cm (atas/bawah/kiri/kanan), Times New Roman 12 pt (keterangan 10 pt),
1,5 spasi, alinea menjorok 1,25 cm tanpa jarak antaralinea, "BAB I" Romawi, sub bab 1.1 dan 1.1.1, nomor halaman awal
Romawi kecil di tengah bawah, halaman isi kanan atas, halaman pertama bab tengah bawah, tabel dan gambar bernomor
berurutan (Tabel 1, Gambar 1), rujukan Harvard Anglia. Bagian: Lembar Pengesahan (Komisi Pembimbing, Koordinator
Program Studi), Pernyataan Bebas Plagiat, Ringkasan, Prakata, Bab I-V, Daftar Pustaka, Lampiran, Biodata.

Pilihan format: **Jenjang** (Sarjana = SKRIPSI, Diploma = TUGAS AKHIR) dan **Bidang penelitian** (eksakta atau non
eksakta; subjudul bawaan Bab I-V mengikuti Lampiran 2 atau 1 pedoman). Isu FP-I1 sampai FP-I6 mencatat yang belum
diatur tegas atau belum didukung (mis. "BAB I. PENDAHULUAN" dalam satu baris, sub bab tingkat ketiga a, b, c, gaya
Harvard Anglia, meterai pada pernyataan).

### Susunan template: satu folder per fakultas

Setiap fakultas punya satu folder di `template-library/<nama-fakultas>/`, berisi:

- **Template Tugas Akhir** (Diploma/Sarjana) dan, bila ada, template proposal: `Template Tugas Akhir - Fakultas … -
  Universitas Syiah Kuala` (laporan akhir dan proposal memakai nama yang sama, dibedakan jenis dokumennya);
- **Template Tugas Akhir Magister** (`tesis.json`): `Template Tugas Akhir Magister - Fakultas … - Universitas Syiah
  Kuala`;
- template prodi (cakupan prodi) hanya bila prodi itu punya jenis dokumen sendiri (saat ini FH: Ilmu Hukum dengan
  Memorandum Hukum dan Studi Kasus).

Template Magister dibuat `poc/scripts/magister.py` dari template Tugas Akhir fakultas yang sama (dipanggil setiap
builder fakultas): aturannya sama, teks sampul, pengesahan, dan pernyataan diubah ke TESIS / Magister. FMIPA dan FP
punya dasar resmi (pedomannya berlaku untuk tesis); FH, FKP, FT, dan FKG belum punya panduan tesis, sehingga isu
pedomannya (FH-I9, FKP-I7, FT-I8, FKG-I7) meminta keputusan approver sebelum template Magister terbit.

### Pilihan format dokumen

Template boleh memuat pilihan format (`options` di `template.schema.json`) yang dipilih mahasiswa di **Data dokumen →
Format**, mis. format prodi FT, jenjang dan bidang penelitian FP, atau gaya rujukan. Setiap pilihan hanya boleh:

- menimpa aturan tertentu; aturannya merujuk aturan pedoman (mis. pedoman prodi) dan baru dapat terbit setelah aturan
  itu disetujui, sama seperti aturan biasa;
- mengganti susunan bagian (key bagian sama, jadi isi dokumen tetap dipakai), menghilangkan bagian, atau mengganti
  parameter bagian (mis. teks sampul).

Pilihan diterapkan berurutan sebelum validasi, render, dan preview, sehingga hasilnya sama di semua tempat. Bagian
dokumen yang tidak dipakai pilihan terpilih tetap tersimpan, hanya tidak dicetak (mahasiswa mendapat peringatan).
Pilihan yang tidak dikenal template diganti pilihan bawaan. Pilihan disimpan di versi template
(`template_versions.format_options_json`, migrasi 0018) dan ikut dibekukan saat terbit.

**Ketentuan khusus prodi lain.** Untuk prodi yang tidak tercakup pilihan format, admin tetap dapat membuat template
turunan: buat template di cakupan prodi, pilih template umum fakultas yang sudah terbit di tab **Induk**, lalu di tab
**Aturan** tautkan hanya aturan yang berbeda ke pedoman prodi (setiap nilai berbeda wajib diberi alasan override).

### Layout pack `basic` 0.3.0

Aturan opsional baru (hanya berlaku bila diisi di template; template lama tidak berubah):

| Aturan | Isi | Dipakai |
|---|---|---|
| `page.chapter_margin_top` | margin atas khusus halaman awal bab | Teknik Mesin (5 cm) |
| `pagination.chapter_page_position` | letak nomor halaman awal bab/halaman bertajuk | FH, Teknik Mesin (tengah bawah) |
| `heading.section.number_format` | `alpha_outline` = sub bab A. / 1. / a. | FH |
| `heading.subsection.font_size` | ukuran subjudul tingkat 2 | Teknik Industri (12 pt) |
| `caption.font_size` | ukuran keterangan gambar/tabel | Teknik Industri (10 pt) |
| `spacing.bibliography_entry_gap` | jarak antarsumber daftar pustaka | FH (2 spasi), Teknik Industri (1 spasi + 12 pt) |
| `citation.style` = `footnote` | sitasi catatan kaki (biblatex verbose-trad2) | FH |

`pack.json` mencantumkan `compatible_versions: ["0.2.0"]`: template yang terbit dengan 0.2.0 tetap sah dan
menghasilkan LaTeX yang sama persis. Aturan baru di skrip pembuat template diberi kode setelah aturan lama
(`LAYOUT_030`), sehingga kode aturan yang sudah disetujui tidak bergeser. Template yang sudah terbit (mis. FH
Memorandum Hukum) mendapat fitur baru lewat **Versi baru**: tambahkan aturan barunya di tab Aturan dan ganti layout
pack ke 0.3.0.

### Judul bab

Judul bab dari template (mis. PENDAHULUAN) adalah judul bawaan. Mahasiswa dapat menggantinya lewat ikon pensil di
atas editor bab, dan mengembalikannya ke judul template kapan saja. Judul pilihan mahasiswa dipakai di daftar isi,
preview, dan PDF. Bagian lain yang dikunci template (mis. ABSTRAK, KATA PENGANTAR) tetap memakai judul template.

### Template dari contoh PDF

Struktur template (urutan halaman awal, judul bab, subbab) bisa diusulkan dari contoh PDF: TA yang sudah diterima
atau PDF template resmi fakultas.

- Saat membuat template: **Template baru → Mulai dari → Unggah contoh PDF**. Usulan ditampilkan dulu, lalu dipasang
  bersama template baru.
- Pada template yang sudah ada: tab **Struktur → Usulkan dari contoh PDF**, tinjau usulan, **Pakai struktur ini**,
  lalu **Simpan struktur**.

Naskara membaca halaman DAFTAR ISI. Bila tidak ada, ia membaca judul di bagian atas tiap halaman. Nilai format
(margin, huruf, spasi, penomoran) tidak diambil dari PDF: nilai itu tetap berasal dari aturan pedoman yang disetujui.
PDF hasil pindai (gambar tanpa teks) tidak dapat dibaca. PDF contoh tidak disimpan.

### Unduh sebagian dokumen

Setelah PDF (draf, preview, atau ekspor) selesai dibuat, panel PDF di editor menawarkan **Unduh semua** dan
**Unduh sebagian…**. Mahasiswa mencentang bagian yang diinginkan (mis. Bab 2 dan Daftar Pustaka untuk dikirim ke
pembimbing). Halaman bagian itu dipotong dari PDF utuh, sehingga nomor halaman, daftar isi, dan rujukan tetap sama
seperti dokumen lengkap. Renderer mencatat halaman tiap bagian saat kompilasi (`main.parts`, satu baris per halaman)
dan menyimpannya di `render_outputs.parts` (migrasi 0017). Hasil render lama tanpa catatan ini dibuat ulang sekali.
PDF sebagian tidak tercatat di buku besar, jadi keasliannya diperiksa dari PDF utuh.

### Bila terasa lambat

Pembuatan PDF memakai LuaLaTeX di dalam Docker dan sangat bergantung pada memori. Di laptop 8 GB yang juga
menjalankan VS Code, Chrome, dan `next dev`, satu PDF bisa butuh 20–50 detik; di mesin yang lega biasanya
beberapa detik.

- Tutup aplikasi berat yang tidak dipakai.
- Beri Docker/WSL memori yang cukup. Buat `%UserProfile%\.wslconfig` berisi `[wsl2]` dan `memory=4GB`, lalu
  jalankan `wsl --shutdown` dan buka ulang Docker Desktop.
- Untuk pemakaian sehari-hari (bukan mengubah kode), jalankan web versi produksi. `next dev` mengompilasi tiap
  halaman saat pertama dibuka, sedangkan versi produksi sudah siap:

  ```bash
  cd apps/web
  npm run build
  npm start
  ```

## 6. Produksi (server kampus)

Ringkasnya (rincian di `docs/19-deploy.md` dan daftar periksa `docs/26-go-live-checklist.md`):

```bash
cd deploy
./scripts/init.sh        # membuat .env dengan kata sandi & kunci acak
nano .env                # isi DOMAIN, ACME_EMAIL, SMTP, Google (opsional)
./scripts/deploy.sh      # periksa konfigurasi, backup, migrasi, security-migrate, jalankan
docker compose -f docker-compose.prod.yml run --rm -it api python -m app.cli create-superadmin --email ... --name ...
```

`check-config` (dijalankan otomatis oleh `deploy.sh`) menolak deploy bila kunci keamanan, HTTPS cookie, atau SMTP
belum benar.

## 7. Menjalankan tes

```bash
# API (di Docker)
docker compose run --rm api pytest

# Web
cd apps/web
npx tsc --noEmit
npx eslint src
npx vitest run
npx playwright test     # end-to-end, butuh aplikasi berjalan
```

## 8. Masalah umum

| Gejala | Penyebab dan solusi |
|---|---|
| Tombol Google tidak muncul | Belum diaktifkan di **Admin → Pengaturan** (atau `GOOGLE_CLIENT_ID`/`SECRET` di `.env` belum diisi) |
| Google: `redirect_uri_mismatch` | Redirect URI di Google Cloud Console harus persis sama, termasuk `http`/`https` dan port |
| PDF tidak pernah selesai | Worker belum berjalan: `docker compose ps`, `docker compose logs worker` |
| "Cap Bitcoin menunggu" lama | Normal sampai satu jam. Bila lebih lama, lihat `last_anchor_error` di `/api/v1/ledger/status` |
| API gagal start: kunci tidak sah | Nilai kunci harus base64 dari 32 byte atau 64 karakter hex. Buat baru dengan `generate-keys` (jangan ganti kunci yang sudah dipakai) |
| `/verifikasi` bilang tidak dikenal | PDF sudah dibuka lalu disimpan ulang di aplikasi lain (anotasi, tanda tangan digital), atau PDF pratinjau. Hanya PDF draf dan final yang dicatat |
