# Laporan — Impor referensi (BibTeX & DOI)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Impor pustaka dari BibTeX (Mendeley/Zotero/JabRef/Google Scholar) dan isi otomatis form referensi dari DOI (Crossref) |

## 1. Impor BibTeX

**Alur:** Pustaka referensi → **Impor BibTeX** → unggah `.bib` atau tempel teks → **Periksa** → daftar entri berstatus → centang yang mau diimpor → **Impor N referensi**.

| Status | Arti |
|---|---|
| Siap diimpor | Lolos validasi yang sama dengan input manual (`ReferenceIn` + `reference.schema.json`) |
| Sudah ada | DOI sama, atau judul + tahun sama dengan referensi di pustaka maupun entri lain di berkas yang sama. Tidak bisa dicentang |
| Tidak dapat diimpor | Jenis tidak didukung (mis. `@patent`), atau judul/penulis/tahun tidak ada. Alasan ditampilkan per entri beserta nomor barisnya |

Peringatan yang tidak memblokir, mis. halaman `e1234` yang tidak sesuai pola, ditampilkan dan field-nya dikosongkan.

**Parser** (`app/modules/references/bibtex.py`) ditulis tanpa dependensi baru dan hanya membaca data; tidak ada makro LaTeX yang dijalankan. Yang didukung:
- `@string` dan gabungan `#`; kurung bersarang; nilai berupa `{…}`, `"…"`, atau angka; nama bulan.
- `@comment` dan `@preamble` diabaikan; `@` di teks bebas tidak membingungkan parser.
- Aksen LaTeX (`\'e`, `{\"o}`, `\c{c}`, `{\ss}`, dll.) diubah ke Unicode; perintah format (`\emph`, `\textbf`) dibuang; `--` menjadi en dash.
- Penulis dalam bentuk "Keluarga, Nama", "Nama Keluarga" (partikel seperti *van der* ikut nama keluarga), "{Organisasi}"; `and others` dibuang.
- Pemetaan jenis: `article`, `book`/`inbook`/`incollection`, `inproceedings`/`conference`, `phdthesis`/`mastersthesis`, `techreport`, `online`/`misc` dengan URL.
- Field: `journal`/`journaltitle`/`booktitle`, `publisher`/`school`/`institution`, `number` menjadi nomor, `pages` dinormalkan `10-20`, `doi` tanpa prefiks `https://doi.org/`, `url` (juga dari `howpublished = {\url{…}}`), `urldate` menjadi tanggal akses.
- Batas: 2 MB dan 1000 entri per berkas.

Impor menyimpan semua entri yang dipilih dalam satu transaksi. Entri duplikat dilewati satu per satu, tidak menggagalkan seluruh impor, dan tercatat di audit (`references.imported`).

## 2. Isi otomatis dari DOI

Di form **Tambah referensi** (termasuk dari dialog sitasi di editor): tempel DOI atau tautan `https://doi.org/…`, lalu klik **Cari**. Form terisi dari Crossref: jenis, judul (markup JATS seperti `<i>` dibuang), penulis/organisasi, tahun, jurnal, penerbit, volume, nomor, dan halaman. Pengguna memeriksa dulu sebelum menyimpan. Kalau DOI tersebut sudah ada di pustaka, pengguna diberi tahu.

| Aspek | Keputusan |
|---|---|
| Data yang keluar | **Hanya DOI**, ke `api.crossref.org`. User-Agent generik tanpa data pengguna. Kontak "polite pool" hanya bila operator mengisi `CROSSREF_MAILTO` |
| Kegagalan | DOI tidak valid (422), tidak ditemukan (404), atau Crossref tidak terjangkau/timeout 8 detik (502, pesan "isi data secara manual") |
| Batas | 60 pencarian per pengguna per jam (dihitung dari audit; indeks laju diperluas di migrasi 0010) |
| Mematikan | `CROSSREF_ENABLED=false` untuk server tanpa akses internet. Form menampilkan pesan yang jelas |

## 3. Pengujian

| Lapisan | Hasil |
|---|---|
| API | 131 → **147** test. Parser: contoh lengkap (`@string`, `#`, aksen, organisasi, partikel nama, `others`, URL dari `howpublished`, `urldate`, peringatan halaman, jenis tak didukung, tanpa tahun), 7 kasus konversi LaTeX, 2 input rusak. API: pratinjau berstatus (duplikat di pustaka & di berkas, pratinjau tidak menyimpan), impor dengan duplikat dilewati, impor ulang, validasi sama dengan input manual, rute tidak bentrok dengan `/references/{id}`. DOI (Crossref di-mock): pemetaan, DOI tidak valid, 404, jaringan putus (502), batas laju, fitur dimatikan |
| E2E | `07-references-import.spec.ts`: tempel BibTeX → 2 siap + 1 tidak didukung (checkbox nonaktif) → impor → muncul di pustaka; impor ulang → semua "sudah ada". Pencarian DOI dengan `CROSSREF_ENABLED=false` → pesan jelas (e2e tidak pernah memanggil Crossref sungguhan) |
