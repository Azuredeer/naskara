# Laporan M7b — Validasi & Pilot (UI)

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Penyorotan masalah di editor, tombol Umpan balik, halaman admin Umpan balik dan Dasbor pilot, pesan pembatasan laju |

## 1. Yang dibangun

| Bagian | Isi |
|---|---|
| Panel Kelengkapan | Setiap masalah kini bisa diklik. Editor pindah ke bagian yang bermasalah, menggulir ke node-nya, memilihnya, lalu menyorotnya dengan garis merah. Sorotan hilang begitu mahasiswa mulai mengetik. Masalah metadata (mis. "Nama dekan belum diisi") langsung membuka **Data dokumen**. Kalau bagian itu sudah dihapus, panel memberi tahu dan meminta periksa ulang |
| Bahasa pesan | Pesan teknis diterjemahkan ke kalimat untuk mahasiswa (`lib/editor/issues.ts`). ID internal seperti `h-abc123` tidak lagi tampil. Contoh: "Ada subjudul yang masih kosong", "Persamaan wajib bernomor menurut pedoman", "Bagian wajib "BAB V" belum ditambahkan — tambahkan dari daftar bagian di kiri" |
| Panel PDF | Saat compile gagal dan error menunjuk sebuah node: tombol **Tunjukkan bagian penyebabnya**, plus ajakan melapor lewat Umpan balik |
| Tombol **Umpan balik** (header, semua halaman) | Kategori: tidak berfungsi / saran / pertanyaan, plus cerita. Di editor, dokumen yang dibuka dan job PDF terakhir di tab itu ikut terlampir otomatis; isi dokumen tidak dikirim (dijelaskan ke pengguna) |
| Admin → **Umpan balik** (super admin) | Filter status (Baru / Diproses / Selesai / Diabaikan / Semua). Kartu berisi pengirim, pesan, halaman, judul dokumen, status/error PDF terakhir, peramban, dan penangan. Aksi: Proses, Tandai selesai, Abaikan, Buka lagi, dengan catatan internal |
| Admin → **Dasbor pilot** (super admin) | Periode 7/30/90 hari. Empat angka ringkas (pengguna aktif, dokumen aktif, persentase render gagal, umpan balik terbuka), grafik render per hari (tooltip: render & gagal), durasi rata-rata dan p95, render dari cache, penyebab kegagalan per kode, umpan balik per kategori, dan tabel harian (WIB) |
| Login & daftar | Pesan 429 dari API ("Terlalu banyak percobaan login gagal. Coba lagi dalam N menit.") tampil apa adanya di form |

## 2. Perbaikan infrastruktur & bug

- **Commit database terjadi SETELAH respons dikirim (penting).** Di FastAPI 0.165, dependency `yield` tanpa `scope` berjalan dengan scope `"request"`: `db.commit()` di `get_db` baru dijalankan setelah respons terkirim. Ada dua akibat:
  1. Klien menerima 200 sebelum data tersimpan, sehingga request berikutnya yang cepat bisa belum melihatnya. Gejalanya: `/auth/me` membalas 401 tepat setelah login dan pengguna terlempar ke form login.
  2. Kalau commit gagal, klien sudah telanjur menerima "berhasil".

  Semua 85 pemakaian kini memakai `DbSession = Depends(get_db, scope="function")`, sehingga commit selesai sebelum respons. Test regresi melarang `Depends(get_db)` kembali muncul di `app/`. Ditemukan saat e2e M7b gagal secara intermiten di mesin yang sedang sibuk.
- **Navigasi setelah login/logout.** Dugaan awal dari trace (`POST /auth/login 200` → `GET /dashboard` → `GET /login?_rsc`) adalah race `router.replace` + `router.refresh`. Ternyata `GET /login` itu redirect server karena 401 dari masalah commit di atas. Login dan logout tetap diubah ke navigasi penuh (`window.location.replace`) sebagai penguatan: tidak ada `refresh` yang bisa menimpa navigasi, dan cache router milik sesi lama ikut terbuang.
- **Database e2e.** `infra/postgres/init` kini juga membuat `usk_e2e`. Sebelumnya hanya `usk_test`, sehingga e2e gagal di Postgres dari compose.

- **IP klien di balik proxy.** Semua request browser lewat proxy Next. Tanpa `FORWARDED_ALLOW_IPS`, uvicorn hanya mempercayai `X-Forwarded-For` dari 127.0.0.1, sehingga di Docker API melihat IP container web untuk **semua** pengguna. Akibatnya batas per IP (30 login gagal, 10 pendaftaran) akan mengunci seluruh pilot sekaligus. `docker-compose.yml` kini mengatur `FORWARDED_ALLOW_IPS`. Di produksi nilainya harus dibatasi ke IP reverse proxy (M8).
- `docker-compose.yml` punya baris kosong ganda di antara semua baris, sisa perbaikan encoding di M5. Sudah dirapikan, dan `docker compose config` sebelum/sesudah identik selain variabel baru.

## 3. Pengujian

| Lapisan | Hasil |
|---|---|
| Vitest | 12 → **18** test (`issues.test.ts`: terjemahan pesan, ID internal tersembunyi, deteksi masalah metadata, pencarian section dari node bersarang) |
| Playwright | 18 → **21** skenario: 20 lulus, 1 dilewati (render PDF penuh, butuh `E2E_RENDER=1`). Skenario baru (`05-pilot.spec.ts`): subjudul kosong di Bab II dituju dari Bab I lewat panel (section aktif berpindah, node tersorot dan terlihat, sorotan hilang saat diketik, masalah metadata membuka Data dokumen); umpan balik dari editor lalu ditindaklanjuti super admin; admin template tidak melihat menu super admin; Dasbor pilot; login dikunci setelah 5 kegagalan |
| API | +1 test regresi scope commit DB (total 120) |
| TypeScript / ESLint | Bersih |

## 4. Batasan

- Error compile LaTeX hanya bisa disorot sampai tingkat node (paragraf/tabel/persamaan), bukan karakter. Error di dalam catatan kaki menunjuk paragraf induknya.
- Statistik dan umpan balik hanya untuk super admin; tampilan per kampus menyusul saat pilot meluas.
- Masalah lintas dokumen (mis. urutan section) menuju bagian terkait tanpa sorotan node.
