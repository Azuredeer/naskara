import { ArrowRight, Check } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { Brand } from "@/components/app-header";
import { HeroVisual } from "@/components/landing/hero-visual";
import { Faq, Features, RevisionNotes, Traceable } from "@/components/landing/sections";
import { PublicHeader } from "@/components/public-header";

// Isi beranda ditulis apa adanya: apa yang dilakukan aplikasi, untuk siapa, dan batasannya.
const POINTS = [
  "Margin, huruf, spasi, penomoran bab, dan daftar isi mengikuti pedoman resmi prodi.",
  "Tempel kutipan dari Google Scholar; daftar pustaka tersusun sendiri.",
  "Unduh draf PDF kapan saja untuk dikirim ke pembimbing.",
  "Teks yang melewati margin ditandai sebelum dikumpulkan.",
];

const STEPS = [
  { n: "1", title: "Pilih template prodimu", text: "Template disusun admin dari pedoman resmi prodi, fakultas, atau universitas." },
  { n: "2", title: "Tulis isinya", text: "Bab dan subjudul wajib sudah disiapkan. Kamu cukup mengisi." },
  { n: "3", title: "Unduh PDF", text: "Draf kapan saja; PDF final setelah semua bagian dan data lengkap." },
];

const primaryCta = "brutal-hover inline-flex h-12 items-center gap-2 rounded-full border-2 border-ink bg-pop-yellow px-6 font-bold text-ink shadow-card";
const secondaryCta = "brutal-hover inline-flex h-12 items-center rounded-full border-2 border-ink bg-surface px-6 font-bold text-ink shadow-card";

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <Suspense fallback={<div className="h-16 border-b-2 border-ink" />}>
        <PublicHeader />
      </Suspense>
      <main className="flex-1">
        <section className="mx-auto grid max-w-6xl items-center gap-12 px-6 pb-16 pt-14 lg:grid-cols-[1.1fr_1fr] lg:pt-20">
          <div>
            <p className="inline-block rounded-full border-2 border-ink bg-surface px-3 py-1 text-xs font-semibold sm:text-sm">
              Untuk mahasiswa FMIPA USK, kampus lain menyusul
            </p>
            <h1 className="mt-5 font-display text-[2.6rem] leading-[1.08] sm:text-[3.4rem]">
              Tulis tugas akhirmu. Formatnya kami ikutkan pedoman kampus.
            </h1>
            <ul className="mt-7 space-y-2.5">
              {POINTS.map((p) => (
                <li key={p} className="flex gap-2.5 text-[1.02rem] text-ink/80">
                  <Check aria-hidden className="mt-1 size-4 shrink-0 text-teal" strokeWidth={3} /> {p}
                </li>
              ))}
            </ul>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/register" className={primaryCta}>
                Daftar gratis <ArrowRight aria-hidden className="size-4" />
              </Link>
              <Link href="/templates" className={secondaryCta}>Cek template prodimu</Link>
            </div>
            <p className="mt-4 text-sm text-muted">Langsung di browser. Tidak perlu instal Word atau LaTeX.</p>
          </div>
          <HeroVisual />
        </section>

        <RevisionNotes />
        <Features />
        <Traceable />

        <section aria-labelledby="how" className="border-y-2 border-ink bg-pop-yellow/40">
          <div className="mx-auto max-w-6xl px-6 py-14">
            <h2 id="how" className="font-display text-3xl sm:text-4xl">Cara pakainya</h2>
            <ol className="mt-8 grid gap-8 md:grid-cols-3">
              {STEPS.map((s) => (
                <li key={s.n} className="flex gap-4">
                  <span className="grid size-10 shrink-0 place-items-center rounded-full border-2 border-ink bg-surface font-display text-lg shadow-card">{s.n}</span>
                  <span>
                    <span className="block font-semibold">{s.title}</span>
                    <span className="mt-1 block text-sm text-ink/75">{s.text}</span>
                  </span>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <Faq />

        <section className="border-t-2 border-ink">
          <div className="mx-auto max-w-6xl px-6 py-16">
            <div className="flex flex-col items-start justify-between gap-6 rounded-2xl border-2 border-ink bg-surface px-8 py-9 shadow-pop md:flex-row md:items-center">
              <div>
                <p className="font-display text-2xl sm:text-3xl">Mulai dari bab yang paling kamu kuasai.</p>
                <p className="mt-1 text-muted">Formatnya menyusul dengan sendirinya. Cek dulu apakah template prodimu sudah ada.</p>
              </div>
              <div className="flex flex-wrap gap-3">
                <Link href="/register" className={primaryCta}>
                  Daftar gratis <ArrowRight aria-hidden className="size-4" />
                </Link>
                <Link href="/templates" className={secondaryCta}>Buka katalog</Link>
              </div>
            </div>
          </div>
        </section>
      </main>
      <footer className="border-t-2 border-ink bg-surface">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-6 py-8 text-sm sm:flex-row sm:items-center sm:justify-between">
          <Brand />
          <nav aria-label="Tautan kaki" className="flex flex-wrap gap-x-5 gap-y-2 text-muted">
            <Link href="/templates" className="hover:text-foreground">Katalog template</Link>
            <Link href="/login" className="hover:text-foreground">Masuk</Link>
            <Link href="/register" className="hover:text-foreground">Daftar</Link>
          </nav>
        </div>
      </footer>
    </div>
  );
}
