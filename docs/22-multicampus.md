# Laporan — Kesiapan multi-kampus

| | |
|---|---|
| Status | **Selesai — menunggu review** |
| Tanggal | 2026-12-05 |
| Lingkup | Kampus/prodi pengguna saat daftar dan di profil; dasbor pilot & umpan balik per cakupan admin (universitas/fakultas/prodi). Backend: commit `f7f1e6d`; UI: §4–5 |
| Dasar | Keputusan PO: pendaftaran terbuka untuk kampus di Aceh dan Indonesia; aplikasi akan dikomersialkan |

## 1. Kampus & prodi pengguna

| Endpoint | Isi |
|---|---|
| `GET /org/public` | **Tanpa login**: universitas, fakultas, departemen, prodi (untuk form daftar). Hanya data organisasi yang memang publik |
| `POST /auth/register` | Field opsional `study_program_id` (divalidasi). Bisa dikosongkan dan dipilih nanti |
| `PUT /auth/me/profile` | Ubah nama, NPM, dan prodi (juga bisa dikosongkan); tercatat di audit (`user.profile_updated`, hanya nama field). Dokumen lama tetap tercatat di prodi saat dibuat |

Dokumen baru mengambil prodi dari profil pembuatnya (perilaku sejak M4). Prodi inilah yang menentukan cakupan data di bawah.

## 2. Data per cakupan admin (`app/modules/access/scoping.py`)

Admin dengan peran **template_admin** atau **template_approver** di suatu scope kini bisa membuka Dasbor pilot dan Umpan balik untuk data **di bawah scope-nya**: universitas ⊃ fakultas ⊃ prodi. Sebelumnya hanya super admin.

| Siapa | Melihat |
|---|---|
| super admin (global) | Semua kampus, termasuk pengguna yang **belum memilih prodi** |
| Admin/approver universitas | Pengguna, dokumen, render, dan umpan balik dari semua prodi di universitas itu |
| Admin/approver fakultas | Hanya prodi di fakultasnya; bisa mempersempit ke satu prodi di bawahnya |
| Mahasiswa / peran lain | Tidak punya akses (403) |

| Endpoint | Perubahan |
|---|---|
| `GET /admin/insight-scopes` | **Baru**: daftar cakupan yang boleh dilihat (untuk pemilih di UI) beserta labelnya, mis. "Universitas A · Fakultas Satu" |
| `GET /admin/stats?scope_type=&scope_id=` | Tanpa parameter memakai cakupan pertama pengguna. Respons kini memuat `scope`. Pengguna & umpan balik difilter lewat prodi pengguna; dokumen, render, dan cache hit lewat prodi dokumen |
| `GET /admin/feedback?scope_type=&scope_id=` | Difilter sama; tiap item kini memuat `user_study_program` |
| `PATCH /admin/feedback/{id}` | Umpan balik di luar cakupan dibalas **404**, sama seperti kalau tidak ada, agar keberadaannya tidak bocor |

Scope yang diminta di luar hak pengguna (fakultas lain, universitas di atasnya, global) ditolak dengan 403.

## 3. Pengujian

| Lapisan | Hasil |
|---|---|
| API | +3 test. Daftar kampus publik tanpa login; daftar dengan prodi (prodi tidak dikenal → 422) dan ubah/kosongkan prodi di profil; matriks cakupan: admin fakultas hanya melihat 1 dari 3 mahasiswa, boleh mempersempit ke prodinya, ditolak untuk fakultas lain/universitas/global, dan tidak bisa mengubah umpan balik fakultas lain (404); approver universitas melihat 2 (tanpa yang belum memilih prodi); super admin melihat semua; mahasiswa 403. Test dasbor & umpan balik M7 tetap lulus |

## 4. UI

| Bagian | Isi |
|---|---|
| Form **Daftar** | Kolom "Program studi (opsional)": ketik nama prodi, fakultas, atau kampus. Semua kata harus cocok (mis. "teknik syiah"), hasil menampilkan fakultas & kampus. Kalau tidak ditemukan: "Lewati dulu; admin dapat menambahkannya" |
| Halaman **Akun** (`/account`, dari nama di header) | Ubah nama, NPM, dan prodi (bisa diganti/dikosongkan) + tautan Ganti password |
| Dashboard mahasiswa | Pengingat bila prodi belum diisi, dengan tautan ke Akun |
| Menu admin | **Dasbor pilot** & **Umpan balik** kini tampil untuk siapa pun yang punya cakupan (bukan hanya super admin) |
| Pemilih **Cakupan** | Cakupan pengguna beserta turunannya, berjenjang: super admin → semua kampus → fakultas → prodi; admin fakultas → fakultasnya → prodi di bawahnya. Kalau hanya satu cakupan, ditampilkan sebagai teks |
| Umpan balik | Tiap kartu menampilkan prodi pengirim ("prodi belum diisi" bila kosong) |

Fungsi pencarian prodi dan penyusunan pilihan cakupan ada di `lib/org.ts` (fungsi murni, diuji Vitest).

## 5. Pengujian UI

| Lapisan | Hasil |
|---|---|
| Vitest | 18 → **23** (`org.test.ts`: urutan kampus/fakultas/prodi, pencarian multi-kata tanpa beda huruf besar, pilihan cakupan admin fakultas & super admin tanpa duplikat, query string) |
| E2E | `08-multicampus.spec.ts`: prodi uji di FMIPA dan kampus lain dibuat lewat API. Daftar dengan memilih prodi lewat pencarian → tanpa pengingat; daftar tanpa prodi → pengingat → isi di Akun → pengingat hilang; admin FMIPA hanya melihat umpan balik FMIPA (cakupan tampil sebagai teks) dan dasbornya berlabel FMIPA; super admin memilih "Kampus Lain" di pemilih cakupan → hanya umpan balik kampus itu |
