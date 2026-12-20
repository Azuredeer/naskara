// Bagian-bagian beranda. Isinya ditulis apa adanya: setiap klaim merujuk fitur yang memang ada di aplikasi,
// dan contoh aturan diambil dari template FMIPA USK 2024 (nilai, halaman, dan kutipan pedoman yang asli).
import { Check, Eye, FileDown, LayoutList, ListChecks, Plus, Quote, Sigma } from "lucide-react";

/* --- Catatan revisi format yang biasa diterima, dan siapa yang kini mengurusnya -------------------- */
const NOTES = [
  { note: "Margin kiri harus 3,5 cm.", fix: "Margin, ukuran kertas, dan huruf diatur template." },
  { note: "Nomor halaman bab di kanan bawah, bagian awal pakai angka romawi.", fix: "Penomoran halaman berpindah sendiri dari i, ii, iii ke 1, 2, 3." },
  { note: "Daftar isi tidak cocok dengan halamannya.", fix: "Daftar isi, daftar tabel, dan daftar gambar dibuat ulang setiap kali PDF dibuat." },
  { note: "Tabel di Bab II harusnya Tabel 2.1.", fix: "Tabel, gambar, dan persamaan dinomori per bab secara otomatis." },
  { note: "Abstrak pakai spasi tunggal.", fix: "Jarak baris tiap bagian mengikuti pedoman, bukan setelan manual." },
  { note: "Daftar pustaka belum urut dan formatnya campur.", fix: "Daftar pustaka disusun dari sitasimu dengan gaya yang ditetapkan prodi." },
];

export function RevisionNotes() {
  return (
    <section aria-labelledby="revisi" className="mx-auto max-w-6xl px-6 py-24">
      <div className="max-w-2xl">
        <h2 id="revisi" className="font-display text-3xl sm:text-4xl">Catatan revisi yang tidak perlu kamu terima lagi</h2>
        <p className="mt-3 text-muted">
          Waktu bimbingan sebaiknya habis untuk isi penelitian, bukan untuk margin dan nomor halaman.
        </p>
      </div>
      <ul className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {NOTES.map((n) => (
          <li key={n.note} className="flex flex-col overflow-hidden rounded-xl border border-border bg-surface shadow-card">
            <p className="flex-1 px-5 pb-4 pt-5 font-serif text-[1.0625rem] leading-snug text-pen">
              “{n.note}”
            </p>
            <p className="flex gap-2.5 border-t border-border bg-[#faf9f6] px-5 py-3 text-sm text-muted">
              <Check aria-hidden className="mt-0.5 size-4 shrink-0 text-accent" strokeWidth={2} /> {n.fix}
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}

/* --- Fitur ------------------------------------------------------------------------------------ */
const FEATURES = [
  { icon: LayoutList, title: "Bab sudah disiapkan",
    text: "Bagian wajib dari pedoman, mulai sampul sampai lampiran, sudah tersusun. Setiap bagian punya panduan singkat tentang isinya." },
  { icon: Eye, title: "Preview A4 saat mengetik",
    text: "Lihat dokumenmu halaman demi halaman, termasuk daftar isi dan nomor halaman, tanpa menunggu PDF." },
  { icon: Quote, title: "Sitasi tanpa ribet",
    text: "Tempel kutipan dari Google Scholar, impor BibTeX, atau isi dari DOI. Daftar pustaka tersusun sendiri." },
  { icon: Sigma, title: "Tabel, gambar, persamaan",
    text: "Persamaan diisi langsung lewat kotak pecahan dan pangkat, tabel tiga garis atau satu garis, gambar cukup ditarik ke editor. Semua dinomori per bab." },
  { icon: ListChecks, title: "Tahu apa yang kurang",
    text: "Panel Kelengkapan menunjukkan bagian dan data yang belum diisi. Klik satu, langsung ke tempatnya." },
  { icon: FileDown, title: "PDF untuk pembimbing",
    text: "Unduh draf kapan saja. Teks yang melewati margin ditandai, dan versi tulisanmu tersimpan di Riwayat." },
];

export function Features() {
  return (
    <section aria-labelledby="fitur" className="border-y border-border bg-surface">
      <div className="mx-auto max-w-6xl px-6 py-24">
        <h2 id="fitur" className="font-display text-3xl sm:text-4xl">Yang kamu dapat</h2>
        <ul className="mt-12 grid gap-x-12 gap-y-10 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <li key={title} className="flex gap-3">
              <Icon aria-hidden className="mt-0.5 size-[18px] shrink-0 text-muted" strokeWidth={1.5} />
              <span>
                <span className="block font-medium">{title}</span>
                <span className="mt-1 block text-sm leading-relaxed text-muted">{text}</span>
              </span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/* --- Aturan yang bisa ditelusuri ke pedoman --------------------------------------------------- */
const RULES = [
  { label: "Margin kiri", value: "3,5 cm", source: "hlm. 50", quote: "Margin kiri = 3,50 cm" },
  { label: "Nomor halaman isi", value: "kanan bawah", source: "hlm. 51", quote: "Nomor-nomor halaman ini ditempatkan di bagian kanan bawah" },
  { label: "Nomor tabel", value: "per bab", source: "hlm. 47", quote: "tabel pertama di Bab II diberi penomoran Tabel 2.1" },
];

export function Traceable() {
  return (
    <section aria-labelledby="sumber" className="mx-auto grid max-w-6xl items-start gap-12 px-6 py-24 lg:grid-cols-[1fr_1.1fr]">
      <div>
        <h2 id="sumber" className="font-display text-3xl sm:text-4xl">Formatnya bukan tebakan</h2>
        <p className="mt-4 leading-relaxed text-muted">
          Setiap aturan di template mencatat halaman dan kutipan pedoman resmi yang menjadi sumbernya. Admin memeriksanya sebelum
          template diterbitkan.
        </p>
        <p className="mt-3 leading-relaxed text-muted">
          Kalau template sengaja berbeda dari pedoman, misalnya agar sama dengan contoh tugas akhir yang sudah diterima prodi,
          alasannya wajib ditulis. Jadi kamu selalu tahu sebuah format datang dari mana.
        </p>
        <p className="mt-5 text-sm text-muted">Contoh dari template Laporan Tugas Akhir FMIPA USK (Panduan TA &amp; Tesis 2024).</p>
      </div>
      <div className="space-y-4">
        {RULES.map((r) => (
          <div key={r.label} className="rounded-xl border border-border bg-surface px-5 py-4 shadow-card">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <span className="font-medium">{r.label}: <span className="text-accent">{r.value}</span></span>
              <span className="font-mono text-xs text-faint">Pedoman {r.source}</span>
            </div>
            <p className="mt-2 border-l-2 border-border pl-3 font-serif text-[15px] text-muted">“{r.quote}”</p>
          </div>
        ))}
        <div className="rounded-xl border border-dashed border-border-strong bg-subtle px-5 py-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <span className="font-medium">Jarak baris isi: <span className="text-accent">1,3 spasi</span></span>
            <span className="rounded-md bg-amber-50 px-2 py-0.5 text-xs font-medium text-warning">Disesuaikan</span>
          </div>
          <p className="mt-2 text-sm text-muted">
            Pedoman hlm. 51 menyebut 1,5 spasi. Template mengikuti jarak baris contoh tugas akhir FMIPA yang sudah diterima, dan
            alasannya tercatat.
          </p>
        </div>
      </div>
    </section>
  );
}

/* --- Pertanyaan umum ---------------------------------------------------------------------------- */
const FAQ = [
  { q: "Apakah PDF-nya pasti lolos pemeriksaan format?",
    a: "Template disusun dari pedoman resmi dan dicocokkan dengan contoh tugas akhir yang sudah diterima, tetapi keputusan akhir tetap ada di prodi dan pembimbingmu. Tetap cek ketentuan terbaru prodimu." },
  { q: "Perlu instal Word atau LaTeX?",
    a: "Tidak. Kamu menulis di browser, dan PDF dibuat di server." },
  { q: "Hurufnya Times New Roman?",
    a: "PDF memakai TeX Gyre Termes, huruf bebas lisensi dengan bentuk dan ukuran yang setara Times New Roman." },
  { q: "Bagaimana kalau pedomannya berubah?",
    a: "Admin menerbitkan versi template baru. Dokumenmu bisa diperbarui ke versi itu tanpa kehilangan isi, dan keadaan sebelumnya tetap tersimpan di Riwayat." },
  { q: "Prodiku belum ada di katalog.",
    a: "Saat ini tersedia untuk FMIPA USK: tujuh program S1 dan D3 Manajemen Informatika. Template prodi lain disusun admin dari pedoman resminya." },
];

export function Faq() {
  return (
    <section aria-labelledby="faq" className="border-t border-border bg-surface">
      <div className="mx-auto max-w-3xl px-6 py-24">
        <h2 id="faq" className="font-display text-3xl sm:text-4xl">Pertanyaan umum</h2>
        <div className="mt-8 space-y-3">
          {FAQ.map((f) => (
            <details key={f.q} className="group rounded-xl border border-border bg-surface">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 font-medium [&::-webkit-details-marker]:hidden">
                {f.q}
                <Plus aria-hidden className="size-4 shrink-0 text-muted transition-transform duration-200 ease-out group-open:rotate-45" strokeWidth={1.5} />
              </summary>
              <p className="px-5 pb-5 text-sm leading-relaxed text-muted">{f.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}
