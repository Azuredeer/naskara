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
