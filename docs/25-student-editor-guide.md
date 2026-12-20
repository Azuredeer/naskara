# 25. Editor mahasiswa lebih mudah: panduan bagian, daftar isi hidup, pratinjau langsung, bantuan DOI

Berdasarkan catatan uji coba pengguna:
- tampilan perlu lebih mudah dipahami (judul, pengesahan, deklarasi, abstrak, dan lain-lain);
- daftar isi sebaiknya berbentuk list;
- perlu pratinjau langsung di samping editor;
- perlu penjelasan cara mendapatkan DOI.

Spasi dan paragraf dinyatakan **sudah sesuai template**.

## Yang berubah
1. **Daftar bagian berkelompok**: *Halaman awal*, *Isi (bab)*, dan *Bagian akhir*.
   - Nama dibuat sederhana: "BAB I Pendahuluan", "Halaman pengesahan".
   - Halaman otomatis kini bisa diklik. Halaman ini menjelaskan isinya dan menampilkan **data yang dipakai** (✓/✗) beserta tombol *Isi data dokumen*.
   - Tanda ● N di sidebar menunjukkan jumlah data yang belum diisi.
2. **Kotak "Apa yang ditulis di sini?"** di setiap bagian.
   - Panduan diambil dari aturan template, misalnya abstrak maksimal 250 kata dan kata kunci 4–6.
   - Logika ada di `lib/editor/section-guide.ts`.
3. **Daftar isi hidup** (klik *Daftar isi*).
   - Bab dan subjudul ditampilkan dengan nomor sesuai aturan penomoran template.
   - Judul subjudul bisa diubah langsung, dan setiap entri bisa dibuka.
   - Subjudul wajib sudah terisi dari template (`default_headings`).
4. **Pratinjau langsung**: panel kanan yang terbuka sejak awal.
   - Kertas, margin, huruf, spasi, indentasi, serta gaya judul bab dan subbab dibaca dari aturan template (`lib/editor/preview-style.ts`).
   - Pratinjau diperbarui saat mengetik. Garis putus-putus menandai perkiraan batas halaman.
   - Hasil akhir yang persis tetap dari PDF (LuaLaTeX). Halaman otomatis tidak dipratinjau.
5. **Bantuan DOI** di form referensi.
   - Panduan "Di mana menemukan DOI?".
   - Bila yang diketik berupa judul, muncul tombol **Cari judul di Crossref ↗**. Tombol ini membuka search.crossref.org di tab baru dari peramban pengguna, tanpa lewat server.

## Pengujian
- Vitest: +5 test (pengelompokan, panduan, kelengkapan data, daftar isi bernomor, gaya pratinjau).
- E2E: `10-student-guide` (2 skenario, termasuk pratinjau yang mengikuti ketikan).
- Pemilih e2e lama disesuaikan dengan nama sidebar baru dan dibatasi ke area editor, karena teks kini juga tampil di pratinjau.

## Tambahan: tempel kutipan dari Google Scholar

Form **Tambah referensi** (di Pustaka referensi dan di dialog **Sitasi** editor, tab "Tambah / tempel dari Google Scholar") kini dibuka dengan satu kotak **Tempel kutipan**. Formatnya dikenali sendiri:

| Yang ditempel | Cara diproses | Akurasi |
|---|---|---|
| **BibTeX**, 1 entri | Diurai server (`/references/import/preview`), lalu form terisi | Akurat |
| **BibTeX**, beberapa entri | Langsung diimpor semua; di editor langsung terpilih untuk dikutip | Akurat |
| DOI, atau kutipan yang mengandung DOI | Data lengkap dari Crossref (hanya DOI yang dikirim, lewat server) | Akurat |
| APA / MLA / Chicago / Harvard / Vancouver tanpa DOI | **Ditebak** dengan pola, tanpa AI (`lib/references/paste-citation.ts`); form terisi dan ditandai "periksa", disertai daftar yang belum terisi | Perlu diperiksa |

Jika yang ditempel bukan DOI atau BibTeX, ada tautan **Cari DOI-nya di Crossref ↗**. Panduan "Cara salin dari Google Scholar" tersedia di bawah kotak.

**Pengujian:** Vitest +8 test (lima contoh persis dari tombol "Kutip" Google Scholar, DOI, tiga penulis, teks tak dikenal). E2E `07` +2 skenario (APA → form terisi → simpan; beberapa BibTeX → semua masuk pustaka). Test DOI lama dipindah ke kotak baru.

## Penyegaran desain "Academic navy" (4 tahap)

Arah desain dipilih pengguna: nuansa akademik dan editorial, tanpa ciri "buatan AI" (gradien ungu, efek kaca, emoji, ikon ✨), nyaman bagi pengguna IT maupun non-IT.

1. **Fondasi**: token warna (kertas `#FAF8F3`, navy `#1E3A5F`, teal untuk status), font Plus Jakarta Sans untuk antarmuka dan Source Serif 4 untuk judul (di-host sendiri lewat `next/font`), ikon lucide, komponen dasar (`components/ui.tsx`), dan garis fokus keyboard.
2. **Halaman umum**: halaman masuk/daftar dua kolom, header dengan navigasi aktif dan menu akun, dashboard berupa kartu dokumen, pustaka referensi.
3. **Editor**: toolbar berikon berkelompok dengan tooltip pintasan, titik status simpan, grup tombol panel, Ctrl+K (cari bagian/perintah), Ctrl+S, dan tanda ✓ untuk bagian yang sudah ditulis.
4. **Admin**: menu berikon berkelompok (Penyusunan / Pengelolaan / Pemantauan), judul serif, gaya tabel `data-table` (header lengket, hover), langkah status versi template (Draf → Dalam review → Terbit), dan penampil PDF peraturan yang lebih tinggi dan lengket.

Nama aksesibel semua tombol dipertahankan; e2e yang menyesuaikan diri hanya pada nama tampilan baru.

## Tambahan: draf PDF, katalog publik, sidebar dropdown, animasi

- **Draf PDF** (`kind: "draft"`, migrasi 0012):
  - memakai `validate_draft` (isi aman dicetak) alih-alih `validate_complete`;
  - watermark `draftwatermark` "DRAF";
  - data wajib yang kosong dicetak sebagai "[… belum diisi]";
  - disimpan 24 jam; PDF final tetap mewajibkan dokumen lengkap;
  - `escape_tex` kini membungkus `[` `]` (mencegah `\[` terbaca sebagai argumen opsional).
- **Katalog template publik**: `GET /api/v1/catalog/templates` (tanpa login; hanya nama, jenis, versi, dan cakupan) dan halaman `/templates` per universitas → fakultas. "Pakai template ini" mengarah ke `/dashboard?template=…`, yang membuka dialog Dokumen baru dengan template terpilih. Redirect login kini menyertakan query.
- **Sidebar editor**: kelompok bisa dibuka-tutup (status di localStorage) dengan progres "selesai/total". Setiap bab bisa dibuka untuk menampilkan subjudulnya (bab aktif terbuka otomatis).
- **Animasi** (pustaka `motion`, `MotionConfig reducedMotion="user"`):
  - transisi halaman (`app/template.tsx`) dan penanda menu aktif yang meluncur;
  - kartu muncul berurutan dan terangkat saat hover, tombol pil yang mengecil sedikit saat ditekan, dialog muncul membal;
  - skeleton berkilau, dan angka statistik yang menghitung naik;
  - dashboard bento dan beranda publik baru.

## Tambahan: neobrutalism + GSAP, PDF di latar, pemeriksaan margin, prodi FMIPA

- **Gaya neobrutalism/komik** (pilihan pengguna: tampilan aplikasi brutal, kertas tulis tetap tenang):
  - kertas krem, garis tinta 2px, bayangan keras bergeser (`shadow-card` 3px, `shadow-pop` 6px);
  - warna pop kuning/pink/cyan/lime, judul Bricolage Grotesque;
  - halftone dan stiker sebagai aksen; tombol `brutal-hover` (terangkat saat hover, "tertekan" saat diklik).
- **GSAP** (`components/gsap-fx.tsx`, lisensi Standard no-charge, boleh komersial):
  - judul memantul kata demi kata; marquee prodi; ScrollTrigger reveal; dashboard pop-in elastis; bintang berputar;
  - semuanya melalui `gsap.matchMedia("(prefers-reduced-motion: no-preference)")`;
  - `motion` tetap dipakai untuk komponen (dropdown, transisi halaman, penanda menu).
- **PDF disiapkan di latar**:
  - draf diminta otomatis saat panel PDF dibuka atau setelah 1 menit tanpa mengetik (maks. sekali per 3 menit);
  - permintaan dengan isi sama ikut job yang sedang berjalan (tanpa duplikat).
- **Pemeriksaan teks keluar batas**:
  - log LaTeX "Overfull \hbox" lebih dari 1 pt dipetakan ke penanda `% node:` / `% section:` / `% page:` di sumber;
  - disimpan di `render_outputs.warnings` (migrasi 0013) dan ditampilkan di panel PDF dengan tombol "Tunjukkan".
- **Tabel identitas** (pengesahan, pernyataan bebas plagiasi) memakai `tabularx`: judul panjang dibungkus di dalam margin (sebelumnya kolom `l` keluar batas kertas).
- **Prodi FMIPA**: 7 S1 (Informatika, Farmasi, Biologi, Kimia, Fisika, Matematika, Statistika) + D3 Manajemen Informatika di `seed/org.json`.
  - Semua memakai template FMIPA dan tampil di kartu katalog.
  - Gelar lulusan tidak tercantum di pedoman FMIPA 2024, jadi dikosongkan (diisi admin).

## Tambahan: tabel, palet persamaan, pratinjau berhalaman, tanpa gimmick

- **Lebar tabel & kolom**: atribut tabel opsional `width_ratio` (0,3–1) dan `col_widths` (proporsi) di schema.
  - Editor: tabel `resizable` (tarik garis kolom) dan pilihan Lebar (Penuh, 3/4, 1/2).
  - Renderer: `column_spec` membentuk kolom `p{}` = (rasio × lebar teks − padding) × proporsi, jadi tidak pernah melewati margin.
- **Palet persamaan** (`lib/editor/math-palette.ts`): Struktur, Huruf Yunani, Operator & relasi, dan Rumus siap pakai.
  - Disisipkan di posisi kursor.
  - Test memastikan semua potongan hanya memakai perintah yang diizinkan `mathguard.py`.
- **Daftar tabel/gambar di editor**: halaman otomatis menampilkan tabel/gambar bernomor beserta judulnya, dengan tombol Buka. Di PDF memang sudah masuk Daftar Tabel/Gambar.
- **Pernyataan bebas plagiasi** mengikuti Lampiran 9 template resmi:
  - identitas menjorok selebar indentasi paragraf (1,25 cm), bukan indentasi halaman pengesahan (3,5 cm);
  - paragraf rata kiri dengan satu baris kosong.
- **Pratinjau berhalaman** (`lib/editor/paginate.ts`):
  - lembar A4 terpisah; potongan di batas baris (tanpa baris yatim/janda); subjudul ikut ke halaman berikutnya; tabel/gambar tidak terbelah;
  - zoom "Pas lebar" atau "100%"; panel pratinjau dilebarkan.
- **Tanpa gimmick** (umpan balik: "jangan AI slop"):
  - bintang berputar, judul memantul, marquee, halftone, stiker miring, kotak statistik warna-warni, dan sapaan "Halo!" dihapus;
  - GSAP dihapus karena tidak lagi dipakai;
  - animasi tersisa: transisi halaman, umpan balik tombol, dropdown;
  - salinan beranda ditulis apa adanya.

## Tambahan: layar laptop, preview seluruh dokumen, penyesuaian dengan contoh TA FMIPA

- **Layar laptop (1366 px)**: daftar bagian otomatis disembunyikan saat preview dibuka (tombol "Bagian" untuk menampilkannya); panel preview ≤ 44vw.
  - Toolbar menjadi satu baris menempel di atas area tulis (bisa digeser bila sempit), tidak lagi mengambang menutupi kertas.
  - Bilah tabel satu baris; pengaturan jarang dipakai ada di menu "Atur tabel".
- **Preview seluruh dokumen** (`components/editor/document-preview.tsx`):
  - halaman judul, pengesahan, pernyataan, deklarasi, abstrak, kata pengantar, daftar isi/tabel/gambar/lampiran (dengan nomor halaman), bab, daftar pustaka, daftar istilah, lampiran, biodata;
  - setiap bagian di halaman baru; nomor romawi untuk bagian awal, angka mulai BAB I;
  - klik halaman membuka bagiannya.
- **"Pratinjau" → "Preview"** di seluruh antarmuka.
- **Perbarui ke versi template terbaru**: `GET/POST /documents/{id}/template-upgrade`.
  - Isi tetap; keadaan lama disimpan sebagai revisi "migration".
  - Editor menampilkan banner bila ada versi terbit yang lebih baru.
- **Penyesuaian dengan contoh TA FMIPA** (keputusan pemilik produk, 7 Des 2026). Template FMIPA v0.3.0:
  - spasi 1,3 (17,9 pt seperti TA, pedoman 1,5);
  - "DAFTAR PUSTAKA" dan BAB II "TINJAUAN PUSTAKA";
  - halaman "Pernyataan Persetujuan Publikasi dan Embargo" (pedoman Lampiran 16: spasi tunggal, mode padat, satu halaman);
  - gelar S1 Informatika = Sarjana Komputer.
  - v0.3.1 (perbandingan halaman demi halaman dengan TA yang diterima):
    - entri Daftar Isi untuk daftar pustaka ikut menjadi "DAFTAR PUSTAKA" (sebelumnya masih "DAFTAR KEPUSTAKAAN");
    - judul bab → subjudul pertama dan jarak sebelum subjudul = 2,6 spasi (satu baris kosong ±36 pt seperti TA; pedoman 3 × 1,5 dan 3 spasi), dengan `override_reason`;
    - nomor halaman tercetak di Pernyataan Bebas Plagiasi, Pernyataan Publikasi dan Deklarasi (pedoman hlm. 45–46 hanya menyembunyikan nomor Halaman Judul dan Pengesahan). Kedua pernyataan juga tercantum di Daftar Isi seperti di TA;
    - identitas Pernyataan Bebas Plagiasi berjarak seperti isi (param `identity_line_spacing: "body"`, sesuai Lampiran 9 dan TA);
    - label "Kata kunci:" tebal seperti TA (param `keywords_label_style: "bold"`; tanpa param label polos sesuai Lampiran 11a).
  - Layout pack (berlaku untuk semua template, mengikuti contoh pedoman Lampiran 11a & 13):
    - abstrak tanpa indentasi baris pertama;
    - Daftar Isi: entri bab tebal, nomor subjudul bertitik ("1.1."), tajuk "Halaman" miring;
    - halaman pengesahan/pernyataan tidak lagi selalu tanpa nomor: nomor disembunyikan hanya bila `hide_page_number` diisi pada item struktur.

  Penyimpangan dari pedoman dicatat dengan `override_reason` (schema template), dan aturan tetap merujuk aturan pedoman; tanpa alasan tetap ditolak. Nilai resmi pedoman: `seed/.../guideline.json` → `official_values`.
- Tetap mengikuti pedoman: nomor halaman footer 2,0 cm; Biodata sebagai bagian tersendiri.

## Tambahan: persamaan isi langsung, gaya garis tabel, unggah gambar, masuk dengan Google, tutorial

- **Persamaan diisi langsung** (`components/editor/math-field.tsx`, pustaka MathLive, MIT; font di `public/mathlive/fonts`):
  - tab "Isi langsung" (bawaan) dan "Kode LaTeX";
  - `/` membuat pecahan, `^` pangkat, `_` indeks, Tab berpindah kotak; palet simbol menyisipkan template dengan kotak kosong (□);
  - keluaran dinormalkan ke LaTeX yang lolos allowlist renderer (`lib/editor/mathlive.ts`, mis. `\mleft` → `\left`). Allowlist tidak dilonggarkan;
  - "Selesai" ditolak selama masih ada kotak kosong;
  - preview halaman merender persamaan dengan KaTeX, perataan dan indentasi mengikuti template.
- **Gaya garis tabel** (`attrs.border_style`): Tiga garis (bawaan, booktabs), Semua garis, Garis tiap baris, Satu garis (hanya di bawah kepala tabel), Tanpa garis.
  - Berlaku sama di editor, preview, dan PDF (`TABLE_BORDERS` di generator, makro `\uskTableRules` di layout pack).
- **Unggah gambar** (`components/file-dropzone.tsx`): area tarik & lepas, tombol "Pilih file dari komputer", tempel dari clipboard (Ctrl+V); jenis dan ukuran diperiksa sebelum diunggah.
- **Masuk dengan Google** (`app/modules/auth/google.py`): OpenID Connect authorization code flow di server.
  - `GET /api/v1/auth/google/start?next=/...` → Google → `GET /api/v1/auth/google/callback`.
  - `state` acak di cookie httponly (10 menit); `next` hanya jalur relatif (cegah open redirect).
  - id_token diterima langsung dari Google lewat TLS; `aud`, `iss`, `exp`, dan `email_verified` diperiksa.
  - Akun dicari menurut `(external_provider, external_subject)`. Bila belum ada, akun dengan email yang sama ditautkan. Bila tetap tidak ada, akun mahasiswa baru dibuat tanpa password. `ALLOWED_EMAIL_DOMAINS` tetap berlaku.
  - Aktif hanya bila `GOOGLE_CLIENT_ID` dan `GOOGLE_CLIENT_SECRET` diisi (`/auth/options` → `google_login`). Redirect URI di Google Cloud Console: `{PUBLIC_BASE_URL}/api/v1/auth/google/callback`.
- **Tutorial animasi** (`components/tour/`): tur sorotan untuk dashboard (6 langkah) dan editor (8 langkah).
  - Tampil otomatis sekali per perangkat (localStorage `usk-tour:<id>:done`); tombol "Tutorial" di header memutarnya lagi.
  - Kendali ←/→/Esc. Sasaran ditandai `data-tour="..."`; bila sasaran tidak tampil, kartu muncul di tengah layar.
  - Animasi mengikuti "kurangi gerakan".
- **Beranda**: bagian "Lihat cara kerjanya" (`components/landing/product-demo.tsx`) memutar alur pilih template → tulis (dengan preview A4) → persamaan & tabel → unduh PDF.
  - Langkah bisa diklik; berhenti saat kursor di atas daftar langkah.
  - Menggantikan blok statis "Cara pakainya".

## Tambahan: desain "meja revisi" (unslop), halaman Panduan, persamaan langsung ke preview, gaya tabel keenam

- **Desain ulang dengan skill unslop** (Damir Sokolovsky, CC BY 4.0). Neobrutalism (garis tinta 2px, bayangan keras, empat warna pop, judul 800, gerak membal) diganti arah "meja revisi":
  - Produk: menyusun format tugas akhir sesuai pedoman prodi. Karakter: teliti, tenang, sedikit hangat. Dunia: kertas A4, tinta biru, penggaris margin.
  - Token di `app/globals.css`: netral hangat (`--background #f6f5f2`, garis rambut `--border #e4e0d8`), tiga peran teks (`foreground`, `muted`, `faint`), satu aksen biru tinta `--accent #24439b`, `--pen` merah hanya untuk catatan revisi pembimbing, bayangan lembut, satu kurva gerak `cubic-bezier(0.22, 1, 0.36, 1)`.
  - Huruf: Plus Jakarta Sans untuk antarmuka, Source Serif 4 untuk judul besar (`.font-display`, bobot 500). Bricolage dihapus. Tidak ada label kapital renggang.
  - Ciri khas: garis ukur bergaya redline (`.measure`), dipakai di halaman contoh beranda (margin 3,5 cm / 3 cm, nomor halaman kanan bawah dirujuk ke pedoman hlm. 51).
  - Logo: tanda halaman dengan garis margin (`BrandMark` di `components/app-header.tsx`), satu warna.
  - `spring`/`softSpring` di `components/motion.tsx` kini tween dengan kurva yang sama (tanpa membal).
- **Halaman Panduan** `/panduan` (publik): 10 langkah dari akun sampai PDF, gambar mini setiap gaya tabel, demo persamaan yang kotaknya bisa diisi (`components/guide/equation-demo.tsx`), pintasan keyboard. Ditautkan dari header publik, footer, menu akun, dan langkah terakhir tur dashboard.
- **Persamaan langsung ke preview**: selama mengedit, rumus yang lengkap dan lolos cek server langsung ditulis ke dokumen, jadi preview halaman ikut berubah tanpa menekan "Selesai". "Batal"/Esc mengembalikan rumus semula.
  - Kelompok palet baru **Isi nilai**: rata-rata, persentase, rumus abc, Pythagoras, Newton II, molaritas, galat relatif dengan kotak angka kosong.
- **Gaya tabel keenam** `header_box` ("Garis judul kolom"): garis di atas dan di bawah judul kolom saja, tanpa garis penutup. Dialog "Sisipkan tabel" kini memilih gaya garis lewat gambar mini (`components/editor/table-style-picker.tsx`). Sel kosong tetap punya tinggi di preview.

## Keaslian dokumen

- Isi dokumen dan revisinya dienkripsi AES-256-GCM di database. Mahasiswa tidak perlu mengatur apa pun.
- Editor → **Riwayat** → **Periksa keaslian**: status enkripsi, revisi dan PDF yang tercatat di buku besar bertanda
  tangan (Ed25519), serta cap waktu Bitcoin terakhir (OpenTimestamps) dengan berkas bukti `.json` + `.ots`.
- Pembimbing atau penguji membuka `/verifikasi` dan mengunggah PDF. Hasilnya *Asli* bila PDF draf/final itu persis
  yang dibuat Naskara. PDF yang sudah diberi anotasi atau disimpan ulang di aplikasi lain terbaca *tidak dikenal*.
- Rincian teknis dan perintah admin: `docs/27-menjalankan-naskara.md` bagian 4.
