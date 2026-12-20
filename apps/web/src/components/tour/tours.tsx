"use client";

// Isi tutorial pengguna baru. Sasaran ditandai atribut data-tour di komponen terkait; bila sasaran tidak tampil
// (mis. layar sempit, panel tertutup), kartu muncul di tengah layar sehingga tur tetap utuh.
import { CircleHelp } from "lucide-react";
import { usePathname } from "next/navigation";
import {
  ChecklistIllustration,
  EquationIllustration,
  LibraryIllustration,
  PdfIllustration,
  TypingIllustration,
  WelcomeIllustration,
} from "./illustrations";
import { startTour, Tour, type TourStep } from "./tour";

const DASHBOARD: TourStep[] = [
  {
    title: "Selamat datang di Naskara",
    body: "Kamu menulis isi tugas akhir; margin, spasi, nomor bab, daftar isi, dan daftar pustaka disusun mengikuti pedoman prodimu. Tur singkat ini kurang dari satu menit.",
    illustration: <WelcomeIllustration />,
  },
  {
    target: "new-document",
    title: "Mulai dokumen baru",
    body: "Pilih template prodimu (misalnya Laporan Tugas Akhir FMIPA). Semua bab wajib langsung disiapkan.",
  },
  {
    target: "doc-list",
    title: "Dokumenmu ada di sini",
    body: "Setiap dokumen menampilkan persen kelengkapan. Klik untuk melanjutkan menulis; semua tersimpan otomatis.",
  },
  {
    target: "nav-references",
    title: "Pustaka",
    body: "Simpan referensi sekali, pakai di semua dokumen. Tempel kutipan dari Google Scholar, impor BibTeX, atau isi dari DOI.",
    illustration: <LibraryIllustration />,
  },
  {
    target: "nav-catalog",
    title: "Katalog template",
    body: "Lihat template yang tersedia untuk fakultas dan program studimu.",
  },
  {
    target: "tour-button",
    title: "Butuh panduan lagi?",
    body: "Klik Tutorial kapan saja untuk memutar tur ini. Di dalam editor ada tur khusus tentang cara menulis, dan Panduan lengkap (menu akunmu) menjelaskan setiap fitur langkah demi langkah.",
  },
];

const EDITOR: TourStep[] = [
  {
    title: "Ini editor dokumenmu",
    body: "Tulis seperti di pengolah kata biasa. Format halaman sudah diatur template, jadi kamu cukup fokus pada isi.",
    illustration: <TypingIllustration />,
  },
  {
    target: "sections",
    title: "Daftar bagian",
    body: "Sampul sampai lampiran sudah tersusun sesuai pedoman. Klik sebuah bagian untuk menulisnya; tanda centang muncul saat bagian itu terisi.",
  },
  {
    target: "toolbar",
    title: "Format & sitasi",
    body: "Pilih jenis paragraf atau subjudul, tebal/miring, daftar, dan sisipkan sitasi dari Pustaka. Nomor subjudul dibuat otomatis.",
  },
  {
    target: "insert-menu",
    title: "Tabel, gambar, persamaan",
    body: "Lewat menu Sisipkan: tabel dengan pilihan gaya garis, gambar (tarik & lepas berkasnya), dan persamaan yang kotak-kotaknya bisa langsung diisi.",
    illustration: <EquationIllustration />,
  },
  {
    target: "metadata",
    title: "Data dokumen",
    body: "Isi judul, nama, NPM, pembimbing, dan tanggal sekali saja. Sampul, halaman pengesahan, dan pernyataan terisi otomatis.",
  },
  {
    target: "progress",
    title: "Kelengkapan",
    body: "Lihat bagian dan data yang belum diisi. Klik sebuah masalah untuk langsung menuju tempatnya.",
    illustration: <ChecklistIllustration />,
  },
  {
    target: "panel-preview",
    title: "Preview halaman",
    body: "Lihat dokumenmu halaman demi halaman dalam ukuran A4, lengkap dengan daftar isi dan nomor halaman.",
  },
  {
    target: "panel-render",
    title: "Unduh PDF",
    body: "Unduh draf kapan saja untuk dikirim ke pembimbing. Versi tulisanmu tersimpan di Riwayat.",
    illustration: <PdfIllustration />,
  },
];

export function DashboardTour() {
  return <Tour id="dashboard" steps={DASHBOARD} />;
}

export function EditorTour() {
  return <Tour id="editor" steps={EDITOR} />;
}

/** Tombol "Tutorial" di header: memutar tur halaman yang sedang dibuka. */
export function TourButton() {
  const pathname = usePathname();
  const id = pathname.startsWith("/documents/") ? "editor" : pathname.startsWith("/dashboard") ? "dashboard" : null;
  if (!id) return null;
  return (
    <button type="button" data-tour="tour-button" onClick={() => startTour(id)} title="Putar tutorial halaman ini"
      className="inline-flex h-8 items-center gap-1.5 rounded-full px-2.5 text-sm font-medium text-muted hover:bg-subtle hover:text-foreground">
      <CircleHelp aria-hidden className="size-4" /> <span className="hidden sm:inline">Tutorial</span>
    </button>
  );
}
