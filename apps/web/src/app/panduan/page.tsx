import type { Metadata } from "next";
import Link from "next/link";
import { Suspense, type ReactNode } from "react";
import { EquationDemo } from "@/components/guide/equation-demo";
import { TableStyleThumb } from "@/components/editor/table-style-picker";
import { PublicHeader } from "@/components/public-header";
import { Kbd } from "@/components/ui";
import { TABLE_BORDER_STYLES } from "@/lib/editor/table-style";

export const metadata: Metadata = {
  title: "Panduan",
  description: "Tutorial langkah demi langkah menulis tugas akhir di Naskara: template, data dokumen, sitasi, tabel, persamaan, PDF, sampai bukti keaslian.",
};

// Tutorial tertulis, bisa dibuka tanpa masuk. Isinya hanya menjelaskan fitur yang memang ada di aplikasi.
// Tur interaktif di dashboard dan editor (components/tour) melengkapi halaman ini.
const STEPS: { id: string; title: string; body: ReactNode }[] = [
  {
    id: "mulai",
    title: "Buat akun dan dokumen",
    body: (
      <>
        <p>Daftar dengan email atau akun Google, lalu buka <b>Dokumen</b> dan pilih <b>Dokumen baru</b>.</p>
        <p>Pilih template prodimu, misalnya <i>Laporan Tugas Akhir (Empiris) FMIPA</i>. Semua bagian wajib, dari sampul sampai lampiran, langsung tersusun. Cek dulu ketersediaannya di <Link href="/templates" className="text-accent underline-offset-2 hover:underline">katalog template</Link>.</p>
      </>
    ),
  },
  {
    id: "data",
    title: "Isi data dokumen sekali saja",
    body: (
      <>
        <p>Klik <b>Data dokumen</b> di bilah atas editor. Isi judul, nama, NPM, program studi, pembimbing beserta NIP, dan tanggal.</p>
        <p>Sampul, halaman pengesahan, dan halaman pernyataan terisi otomatis dari data ini. Kalau ada yang berubah, cukup ubah di sini.</p>
      </>
    ),
  },
  {
    id: "menulis",
    title: "Menulis bagian demi bagian",
    body: (
      <>
        <p>Daftar bagian ada di sisi kiri. Klik sebuah bagian untuk menulisnya; tanda centang muncul begitu bagian itu terisi. Di bawah judul bagian ada panduan singkat tentang isinya.</p>
        <p>Pilih <b>Subjudul (1.1)</b> atau <b>Sub-subjudul (1.1.1)</b> dari menu jenis paragraf. Nomornya dibuat sendiri dan ikut berubah saat urutan bergeser. Tulisan tersimpan otomatis setiap beberapa detik.</p>
        <p>Butuh layar yang lebih lega? Tekan <Kbd>Ctrl</Kbd> + <Kbd>.</Kbd> untuk mode fokus.</p>
      </>
    ),
  },
  {
    id: "sitasi",
    title: "Sitasi dan daftar pustaka",
    body: (
      <>
        <p>Simpan referensi di <b>Pustaka</b>: tempel kutipan dari Google Scholar, impor berkas BibTeX, atau isi dari DOI. Referensi yang sama bisa dipakai di semua dokumenmu.</p>
        <p>Di editor, klik <b>Sitasi</b>, cari referensinya, lalu pilih bentuknya: dalam kurung (Kim, 2002) atau naratif, Kim (2002). Daftar pustaka disusun dari sitasi yang kamu pakai, dengan gaya yang ditetapkan prodi.</p>
      </>
    ),
  },
  {
    id: "tabel",
    title: "Tabel dan gaya garisnya",
    body: (
      <>
        <p>Buka <b>Sisipkan → Tabel</b>, tulis judul tabel, tentukan jumlah baris dan kolom, lalu pilih gaya garis. Gayanya bisa diganti kapan saja dari bilah tabel yang muncul saat kursor ada di dalam tabel.</p>
        <ul className="not-prose mt-5 grid gap-3 sm:grid-cols-2">
          {TABLE_BORDER_STYLES.map((s) => (
            <li key={s.id} className="flex items-center gap-4 rounded-lg border border-border bg-surface p-3">
              <TableStyleThumb style={s.id} />
              <span>
                <span className="block text-sm font-medium text-foreground">{s.label}</span>
                <span className="block text-[13px] leading-snug text-muted">{s.hint}</span>
              </span>
            </li>
          ))}
        </ul>
        <p>Tarik garis antarkolom untuk mengatur lebarnya, atau pilih lebar tabel ¾ dan ½ halaman. Di PDF, tabel tidak pernah melewati margin. Untuk tabel tanpa nomor seperti biodata, centang <b>Tanpa nomor</b> di menu <b>Atur tabel</b>.</p>
      </>
    ),
  },
  {
    id: "gambar",
    title: "Gambar",
    body: (
      <p>Buka <b>Sisipkan → Gambar</b>, lalu tarik berkas PNG atau JPEG ke kotak unggah, pilih dari komputer, atau tempel dengan <Kbd>Ctrl</Kbd> + <Kbd>V</Kbd>. Judul gambar wajib diisi, tanpa titik di akhir. Gambar dinomori per bab dan masuk ke Daftar Gambar.</p>
    ),
  },
  {
    id: "persamaan",
    title: "Persamaan yang kotaknya bisa langsung diisi",
    body: (
      <>
        <p>Buka <b>Sisipkan → Persamaan</b>. Dalam mode <b>Isi langsung</b> kamu tidak perlu menulis kode: pilih bentuk dari palet (pecahan, akar, pangkat, sigma, huruf Yunani), lalu isi kotak-kotaknya. Ketik <Kbd>/</Kbd> untuk pecahan, <Kbd>^</Kbd> untuk pangkat, <Kbd>_</Kbd> untuk indeks, dan <Kbd>Tab</Kbd> untuk pindah ke kotak berikutnya.</p>
        <p>Kelompok <b>Isi nilai</b> berisi rumus yang angkanya tinggal kamu isi, misalnya rata-rata, persentase, atau rumus abc dengan angka. Begitu semua kotak terisi, persamaan langsung tampil di preview halaman lengkap dengan nomornya, misalnya (2.1).</p>
        <div className="not-prose my-5"><EquationDemo /></div>
        <p>Sudah terbiasa dengan LaTeX? Pindah ke mode <b>Kode LaTeX</b>. Kedua mode menyimpan rumus yang sama.</p>
      </>
    ),
  },
  {
    id: "rujukan",
    title: "Referensi silang dan catatan kaki",
    body: (
      <p>Untuk menyebut “lihat Tabel 2.1” atau “Gambar 3.2”, pakai <b>Sisipkan → Referensi silang</b>. Nomornya ikut berubah sendiri kalau tabel atau gambar berpindah bab. Catatan kaki ada di menu yang sama.</p>
    ),
  },
  {
    id: "cek",
    title: "Cek kelengkapan dan preview",
    body: (
      <>
        <p><b>Kelengkapan</b> menunjukkan bagian dan data yang belum diisi. Klik satu masalah, editor langsung menuju tempatnya.</p>
        <p><b>Preview</b> menampilkan dokumen halaman demi halaman dalam ukuran A4, lengkap dengan daftar isi, nomor halaman, tabel, dan persamaan, tanpa menunggu PDF dibuat.</p>
      </>
    ),
  },
  {
    id: "pdf",
    title: "Unduh PDF untuk pembimbing",
    body: (
      <p>Buka panel <b>PDF</b>. Draf bisa diunduh kapan saja, bahkan saat masih ada bagian kosong. Teks yang melewati margin akan ditandai. Setiap versi tulisanmu tersimpan di <b>Riwayat</b>, jadi kamu bisa kembali ke versi sebelumnya.</p>
    ),
  },
  {
    id: "keaslian",
    title: "Buktikan keaslian naskahmu",
    body: (
      <>
        <p>Isi dokumenmu dienkripsi saat tersimpan. Setiap revisi dan setiap PDF draf atau final dicatat sidik jarinya di buku besar bertanda tangan, lalu dicap waktu ke blockchain Bitcoin. Isi naskah tidak pernah ikut dikirim, hanya sidik jarinya.</p>
        <p>Di panel <b>Riwayat</b>, tekan <b>Periksa keaslian</b> untuk melihat semuanya masih utuh. Pembimbing bisa mengunggah PDF darimu di halaman <Link href="/verifikasi" className="text-accent underline-offset-2 hover:underline">Verifikasi PDF</Link> untuk memastikan PDF itu persis yang kamu buat, tanpa perlu akun.</p>
      </>
    ),
  },
];

const KEYS: [ReactNode, string][] = [
  [<><Kbd>Ctrl</Kbd> + <Kbd>K</Kbd></>, "Cari bagian atau jalankan perintah"],
  [<><Kbd>Ctrl</Kbd> + <Kbd>S</Kbd></>, "Simpan sekarang"],
  [<><Kbd>Ctrl</Kbd> + <Kbd>.</Kbd></>, "Mode fokus"],
  [<><Kbd>Ctrl</Kbd> + <Kbd>B</Kbd> / <Kbd>I</Kbd> / <Kbd>U</Kbd></>, "Tebal, miring, garis bawah"],
  [<><Kbd>Ctrl</Kbd> + <Kbd>Z</Kbd> / <Kbd>Y</Kbd></>, "Batalkan, ulangi"],
  [<><Kbd>Ctrl</Kbd> + <Kbd>Enter</Kbd></>, "Selesai mengisi persamaan"],
];

export default function GuidePage() {
  return (
    <div className="flex flex-1 flex-col">
      <Suspense fallback={<div className="h-16 border-b border-border" />}>
        <PublicHeader />
      </Suspense>
      <main className="mx-auto w-full max-w-6xl flex-1 px-6 pb-24 pt-12 lg:pt-16">
        <header className="max-w-2xl">
          <p className="text-sm text-muted">Panduan</p>
          <h1 className="mt-3 font-display text-4xl leading-[1.1] tracking-[-0.02em] sm:text-5xl">Dari dokumen kosong sampai PDF untuk pembimbing</h1>
          <p className="mt-5 text-lg leading-relaxed text-muted">
            Sebelas langkah, urut seperti kamu akan memakainya. Di dalam aplikasi, tombol <b className="font-medium text-foreground">Tutorial</b> di
            bilah atas memutar tur singkat yang menunjuk langsung ke tombol-tombolnya.
          </p>
        </header>

        <div className="mt-16 grid gap-12 lg:grid-cols-[220px_minmax(0,1fr)] lg:gap-16">
          <nav aria-label="Isi panduan" className="hidden lg:block">
            <ol className="sticky top-24 space-y-0.5 text-sm">
              {STEPS.map((s, i) => (
                <li key={s.id}>
                  <a href={`#${s.id}`} className="flex gap-3 rounded-md px-2 py-1.5 text-muted transition-colors hover:bg-subtle hover:text-foreground">
                    <span className="w-5 shrink-0 font-mono text-xs leading-5 text-faint tabular-nums">{String(i + 1).padStart(2, "0")}</span>
                    <span className="leading-5">{s.title}</span>
                  </a>
                </li>
              ))}
              <li>
                <a href="#pintasan" className="flex gap-3 rounded-md px-2 py-1.5 text-muted transition-colors hover:bg-subtle hover:text-foreground">
                  <span className="w-5 shrink-0" /> <span className="leading-5">Pintasan keyboard</span>
                </a>
              </li>
            </ol>
          </nav>

          <div className="max-w-[46rem]">
            <ol className="space-y-16">
              {STEPS.map((s, i) => (
                <li key={s.id} id={s.id} className="scroll-mt-24">
                  <div className="flex items-baseline gap-4">
                    <span className="font-mono text-sm text-accent tabular-nums">{String(i + 1).padStart(2, "0")}</span>
                    <h2 className="font-display text-2xl leading-tight sm:text-[1.75rem]">{s.title}</h2>
                  </div>
                  <div className="mt-4 space-y-4 text-[15px] leading-relaxed text-muted sm:pl-10 [&_b]:font-medium [&_b]:text-foreground">
                    {s.body}
                  </div>
                </li>
              ))}
            </ol>

            <section id="pintasan" aria-labelledby="pintasan-judul" className="mt-20 scroll-mt-24 sm:pl-10">
              <h2 id="pintasan-judul" className="font-display text-2xl">Pintasan keyboard</h2>
              <dl className="mt-5 divide-y divide-border overflow-hidden rounded-xl border border-border bg-surface text-sm">
                {KEYS.map(([k, label]) => (
                  <div key={label} className="flex items-center justify-between gap-4 px-4 py-3">
                    <dt className="text-muted">{label}</dt>
                    <dd className="shrink-0 text-muted">{k}</dd>
                  </div>
                ))}
              </dl>
            </section>

            <div className="mt-16 flex flex-wrap items-center gap-3 sm:pl-10">
              <Link href="/register" className="inline-flex h-11 items-center rounded-lg bg-accent px-5 font-medium text-white transition-colors hover:bg-accent-hover">Mulai menulis</Link>
              <Link href="/templates" className="inline-flex h-11 items-center rounded-lg border border-border-strong bg-surface px-5 font-medium transition-colors hover:bg-[#faf9f6]">Cek template prodimu</Link>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
