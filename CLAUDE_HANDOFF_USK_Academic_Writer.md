# Claude Project Handoff — USK Academic Writer

Gunakan dua dokumen terlampir:
1. `USK_Academic_Writer_PRD_Technical_Handoff.docx`
2. `USK_Academic_Writer_Development_Plan.xlsx`

## Peran
Bertindak sebagai Senior Product Engineer, Software Architect, dan Technical Lead.

## Konteks
Membangun platform penulisan akademik berbasis web yang memungkinkan mahasiswa Universitas Syiah Kuala menulis melalui editor visual, sementara sistem mengelola struktur, format, sitasi, dan pembuatan PDF berdasarkan pedoman resmi yang telah diverifikasi.

## Keputusan yang sudah ditetapkan
- Platform: Web.
- Cakupan: Universitas Syiah Kuala.
- Pengelolaan template: berdasarkan program studi, dengan dukungan aturan universitas/fakultas jika relevan.
- LaTeX: hanya di backend.
- Pengalaman menulis: kombinasi editor visual dan PDF preview.
- Pedoman resmi: belum tersedia.
- Arsitektur: modular monolith + isolated rendering worker.
- MVP: satu program studi pilot dan satu jenis dokumen, ditentukan setelah pedoman dikumpulkan.

## Aturan yang tidak boleh dilanggar
- Jangan mengarang aturan USK: margin, ukuran kertas, font, spasi, struktur bab, penomoran, dan gaya sitasi harus menunggu pedoman resmi.
- Pisahkan Template Schema, Document Schema, dan Rendering Engine.
- Simpan konten sebagai structured JSON tervalidasi, bukan satu teks panjang atau LaTeX mentah.
- Template published bersifat immutable; dokumen mengunci versi template.
- Setiap aturan menyimpan sumber dokumen, halaman, kutipan, status verifikasi, reviewer, dan waktu verifikasi.
- LaTeX compiler harus terisolasi, shell escape dan network dinonaktifkan, dengan batas CPU/memori/waktu.
- Jangan membangun semua fitur sekaligus.

## Cara mulai
1. Baca PRD dan seluruh sheet workbook.
2. Buat rencana discovery: stakeholder, dokumen pedoman, contoh skripsi yang disetujui, dan cara memilih prodi pilot.
3. Buat technical proof of concept JSON → LaTeX → PDF.
4. Uji bahwa perubahan konfigurasi template tidak memerlukan perubahan kode generator.
5. Sajikan desain teknis dan acceptance criteria sebelum implementasi.
6. Kerjakan satu milestone, uji, dokumentasikan, lalu berhenti untuk review.

## Output pertama yang diminta dari Claude
- Daftar pertanyaan discovery yang benar-benar penting.
- Daftar artefak pedoman yang harus dikumpulkan.
- Rencana PoC maksimal dengan ruang lingkup kecil.
- Usulan struktur repository awal.
- Risiko teknis dan keputusan yang masih terbuka.
