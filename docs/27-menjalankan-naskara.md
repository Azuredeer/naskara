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

# 3) isi data awal: universitas & fakultas, pedoman + template FMIPA, FKP, dan FH, logo USK
docker compose run --rm api python -m app.cli seed-org
docker compose run --rm api python -m app.cli seed-fmipa
docker compose run --rm api python -m app.cli seed-fkp
docker compose run --rm api python -m app.cli seed-fh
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
4. Setelah terbit, template muncul di katalog mahasiswa.

Detail teknis alat penyusunan: `docs/23-template-from-regulations.md`.

### Template FKP (Fakultas Kelautan dan Perikanan)

`python -m app.cli seed-org` menambahkan empat prodi FKP: Budidaya Perairan, Ilmu Kelautan, Pemanfaatan Sumberdaya
Perikanan, dan Teknologi Industri Hasil Perikanan. `python -m app.cli seed-fkp` lalu mengisi pedoman **FKP-USK**
(memakai PDF yang sudah diunggah admin bila ada) dengan 83 aturan dari *Panduan Penulisan Tugas Akhir FKP USK 2024*
(Keputusan Rektor No. 4126/UN11/KPT/2024), masing-masing dengan halaman dan kutipan yang langsung diperiksa ke PDF,
5 isu (FKP-I1–I5) untuk hal yang tidak diatur tegas, serta **satu template per prodi per jenis dokumen**: Skripsi (S1)
dan Proposal Skripsi (S1) untuk tiap prodi, masing-masing di cakupan prodinya (8 template draf).

Template disimpan per fakultas di `template-library/<nama-fakultas>/`, mis.
`template-library/fakultas-kelautan-dan-perikanan/skripsi-ilmu-kelautan.json`. Sumber template FKP adalah satu skrip:
`poc/scripts/build_fkp_template.py` (jalankan ulang bila nilai diubah). Semua aturan mula-mula berstatus *extracted*:
approver FKP memverifikasi aturan dan memutuskan isu, lalu tiap template diajukan, disetujui, dan diterbitkan.

### Template FH (Fakultas Hukum)

`python -m app.cli seed-org` menambahkan Fakultas Hukum dengan prodi **Ilmu Hukum** (S1, Sarjana Hukum).
`python -m app.cli seed-fh` lalu mengisi pedoman **FH-USK** dari *Panduan Tugas Akhir Program Studi Hukum Fakultas
Hukum USK Tahun 2018-2023* (Keputusan Dekan, Juli 2018; 93 hlm.) dengan 82 aturan, masing-masing dengan halaman PDF
dan kutipan yang sudah dicocokkan ke PDF, 8 isu (FH-I1–I8), serta empat template draf di cakupan prodi Ilmu Hukum:

| Template | Isi |
|---|---|
| Skripsi (S1) | BAB I Pendahuluan, II Kerangka Pemikiran, III Hasil Penelitian dan Pembahasan, IV Penutup |
| Memorandum Hukum (S1) | Pendahuluan, Pemeriksaan Dokumen, Pendapat Hukum, Penutup |
| Studi Kasus (S1) | Pendahuluan, Ringkasan Putusan, Pertimbangan Hukum dan Analisis Putusan, Penutup |
| Usulan Penelitian Skripsi | Model I Yuridis Normatif: butir B–F dipetakan ke BAB I–V |

Sumbernya satu skrip: `poc/scripts/build_fh_template.py`. PDF pedoman tidak disimpan di repo: unggah lewat
**Admin → Pedoman → FH-USK** (sebelum atau sesudah seed), lalu kutipan diperiksa otomatis.

Perlu diputuskan pemilik pedoman sebelum template diterbitkan:

- **FH-I1**: pedoman ini untuk Tahun Akademik 2018-2023. Pastikan masih berlaku atau minta versi terbaru ke fakultas.
- **FH-I2–I4**: tiga ketentuan FH belum dapat dibentuk layout pack `basic` 0.2.0: rujukan berupa catatan kaki
  (Turabian, Ibid./Op.cit./Loc.cit.), penomoran sub bab A./1./a., dan nomor halaman di tengah bawah pada halaman awal
  bab. Sementara mahasiswa menulis rujukan dengan fitur catatan kaki editor, sub bab bernomor 1.1, dan semua nomor
  halaman di kanan atas.
- **FH-I5–I8**: hal yang tidak diatur atau saling bertentangan di dalam pedoman (lihat catatan tiap aturan).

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
