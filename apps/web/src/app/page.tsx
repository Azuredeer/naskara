import { ArrowRight, BookOpenCheck, FileDown, LayoutGrid, ListTree, PenLine, Quote } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { BounceHeadline, Marquee, ScrollReveal, SpinStar } from "@/components/gsap-fx";
import { HeroVisual } from "@/components/landing/hero-visual";
import { PublicHeader } from "@/components/public-header";

const STEPS = [
  { icon: LayoutGrid, title: "Pilih template prodi", text: "Disusun dari pedoman resmi prodi, fakultas, atau universitas.", color: "bg-pop-yellow" },
  { icon: PenLine, title: "Tulis isinya saja", text: "Subjudul wajib, nomor, dan daftar isi sudah disiapkan.", color: "bg-pop-pink" },
  { icon: FileDown, title: "Unduh PDF rapi", text: "Draf kapan saja untuk pembimbing; PDF final saat lengkap.", color: "bg-pop-cyan" },
];

const FEATURES = [
  { icon: BookOpenCheck, title: "Sesuai pedoman resmi", text: "Margin, huruf, spasi, dan penomoran diambil dari peraturan kampus — bukan tebakan.", wide: true, color: "bg-pop-lime" },
  { icon: Quote, title: "Sitasi otomatis", text: "Tempel BibTeX/APA dari Google Scholar, daftar pustaka jadi sendiri.", color: "bg-surface" },
  { icon: ListTree, title: "Daftar isi hidup", text: "Ubah subjudul, daftar isi ikut berubah.", color: "bg-surface" },
  { icon: FileDown, title: "Cek batas kertas otomatis", text: "Teks yang melewati margin langsung ditandai sebelum dikumpulkan.", wide: true, color: "bg-pop-yellow" },
];

const PRODI = ["Informatika", "Farmasi", "Biologi", "Kimia", "Fisika", "Matematika", "Statistika", "D3 Manajemen Informatika"];

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <Suspense fallback={<div className="h-16 border-b-2 border-ink" />}>
        <PublicHeader />
      </Suspense>
      <main className="flex-1">
        <section className="halftone relative overflow-hidden">
          <div className="mx-auto grid max-w-6xl items-center gap-10 px-6 pb-16 pt-14 lg:grid-cols-[1.1fr_1fr] lg:pt-20">
            <div>
              <p className="sticker inline-flex -rotate-2 items-center gap-2 rounded-full bg-pop-pink px-3 py-1 text-xs font-bold text-ink">
                ★ Untuk mahasiswa di Aceh & seluruh Indonesia
              </p>
              <BounceHeadline
                text="Skripsi rapi, tanpa ribet format."
                highlight="rapi"
                className="mt-6 font-display text-[2.8rem] leading-[1.05] sm:text-6xl lg:text-7xl"
              />
              <p className="mt-6 max-w-xl text-lg text-muted">
                Fokus menulis penelitianmu. Margin, spasi, penomoran bab, daftar isi, dan daftar pustaka mengikuti template resmi prodi secara otomatis.
              </p>
              <div className="mt-8 flex flex-wrap gap-4">
                <Link href="/register" className="brutal-hover group inline-flex h-13 items-center gap-2 rounded-full border-2 border-ink bg-pop-yellow px-7 text-base font-bold text-ink shadow-pop">
                  Mulai gratis <ArrowRight aria-hidden className="size-5 transition-transform group-hover:translate-x-1" />
                </Link>
                <Link href="/templates" className="brutal-hover inline-flex h-13 items-center gap-2 rounded-full border-2 border-ink bg-surface px-7 text-base font-bold text-ink shadow-pop">
                  Lihat katalog template
                </Link>
              </div>
            </div>
            <div className="relative">
              <SpinStar className="absolute -left-2 -top-6 z-10 size-20" />
              <HeroVisual />
            </div>
          </div>
        </section>

        <Marquee items={PRODI.map((p) => `FMIPA ${p}`)} />

        <ScrollReveal>
          <section aria-labelledby="how" className="mx-auto max-w-6xl px-6 py-16">
            <h2 id="how" className="reveal font-display text-4xl">Cara kerjanya</h2>
            <div className="mt-8 grid gap-5 md:grid-cols-3">
              {STEPS.map(({ icon: Icon, title, text, color }, i) => (
                <div key={title} className={`reveal brutal-hover rounded-2xl border-2 border-ink ${color} p-6 shadow-pop`}>
                  <span className="flex items-center justify-between">
                    <span className="sticker grid size-11 place-items-center rounded-xl bg-surface"><Icon aria-hidden className="size-5" /></span>
                    <span className="font-display text-4xl text-ink/30">0{i + 1}</span>
                  </span>
                  <p className="mt-5 font-display text-xl">{title}</p>
                  <p className="mt-1 text-sm text-ink/75">{text}</p>
                </div>
              ))}
            </div>
          </section>

          <section aria-labelledby="features" className="mx-auto max-w-6xl px-6 py-10">
            <h2 id="features" className="reveal font-display text-4xl">Yang kamu dapat</h2>
            <div className="mt-8 grid gap-5 md:grid-cols-3">
              {FEATURES.map(({ icon: Icon, title, text, wide, color }) => (
                <div key={title} className={`reveal brutal-hover rounded-2xl border-2 border-ink ${color} p-6 shadow-pop ${wide ? "md:col-span-2" : ""}`}>
                  <Icon aria-hidden className="size-7" />
                  <p className="mt-4 font-display text-xl">{title}</p>
                  <p className="mt-1 max-w-md text-sm text-ink/75">{text}</p>
                </div>
              ))}
            </div>
          </section>

          <section className="mx-auto max-w-6xl px-6 pb-20 pt-10">
            <div className="reveal flex flex-col items-start justify-between gap-6 rounded-3xl border-2 border-ink bg-accent px-8 py-10 text-white shadow-[8px_8px_0_#121212] md:flex-row md:items-center">
              <div>
                <p className="font-display text-3xl">Prodimu sudah didukung?</p>
                <p className="mt-1 text-white/80">Cek katalog template per fakultas dan program studi.</p>
              </div>
              <Link href="/templates" className="brutal-hover inline-flex h-12 items-center gap-2 rounded-full border-2 border-ink bg-pop-yellow px-6 font-bold text-ink shadow-card">
                Buka katalog <ArrowRight aria-hidden className="size-4" />
              </Link>
            </div>
          </section>
        </ScrollReveal>
      </main>
      <footer className="border-t-2 border-ink py-6 text-center text-xs text-muted">USK Academic Writer · Platform penulisan karya ilmiah</footer>
    </div>
  );
}
