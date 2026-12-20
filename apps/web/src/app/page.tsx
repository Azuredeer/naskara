import { ArrowRight, Check } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { Brand } from "@/components/app-header";
import { HeroVisual } from "@/components/landing/hero-visual";
import { ProductDemo } from "@/components/landing/product-demo";
import { Faq, Features, RevisionNotes, Traceable } from "@/components/landing/sections";
import { PublicHeader } from "@/components/public-header";

// Isi beranda ditulis apa adanya: apa yang dilakukan aplikasi, untuk siapa, dan batasannya.
const POINTS = [
  "Margin, huruf, spasi, penomoran bab, dan daftar isi mengikuti pedoman resmi prodi.",
  "Tempel kutipan dari Google Scholar; daftar pustaka tersusun sendiri.",
  "Unduh draf PDF kapan saja untuk dikirim ke pembimbing.",
  "Teks yang melewati margin ditandai sebelum dikumpulkan.",
];


const primaryCta = "inline-flex h-12 items-center gap-2 rounded-lg bg-accent px-5 font-medium text-white transition-[background-color,transform] duration-150 hover:bg-accent-hover active:scale-[0.98]";
const secondaryCta = "inline-flex h-12 items-center rounded-lg border border-border-strong bg-surface px-5 font-medium text-foreground transition-colors duration-150 hover:bg-hover";

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <Suspense fallback={<div className="h-16 border-b border-border" />}>
        <PublicHeader />
      </Suspense>
      <main className="flex-1">
        <section className="mx-auto grid max-w-6xl items-center gap-16 px-6 pb-24 pt-12 lg:min-h-[calc(100svh-4rem)] lg:grid-cols-[1.2fr_1fr] lg:py-16">
          <div>
            <p className="text-sm text-muted">Untuk mahasiswa perguruan tinggi di Aceh, dari D3 sampai S2</p>
            <h1 className="mt-4 font-display text-[2.5rem] leading-[1.06] tracking-[-0.02em] sm:text-[3.25rem] xl:text-[3.5rem]">
              Tulis tugas akhirmu. Formatnya kami ikutkan pedoman kampus
            </h1>
            <ul className="mt-8 space-y-3">
              {POINTS.map((p) => (
                <li key={p} className="flex gap-3 text-[1.0625rem] leading-relaxed text-muted">
                  <Check aria-hidden className="mt-1.5 size-4 shrink-0 text-accent" strokeWidth={2} /> {p}
                </li>
              ))}
            </ul>
            <div className="mt-10 flex flex-wrap gap-3">
              <Link href="/register" className={primaryCta}>
                Daftar gratis <ArrowRight aria-hidden className="size-4" />
              </Link>
              <Link href="/templates" className={secondaryCta}>Cek template prodimu</Link>
            </div>
            <p className="mt-4 text-sm text-faint">Langsung di browser. Tidak perlu instal Word atau LaTeX.</p>
          </div>
          <HeroVisual />
        </section>

        <ProductDemo />
        <RevisionNotes />
        <Features />
        <Traceable />

        <Faq />

        <section className="border-t border-border">
          <div className="mx-auto max-w-6xl px-6 py-24">
            <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
              <div>
                <p className="font-display text-3xl sm:text-4xl">Mulai dari bab yang paling kamu kuasai</p>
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
      <footer className="border-t border-border bg-surface">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-6 py-8 text-sm sm:flex-row sm:items-center sm:justify-between">
          <Brand />
          <nav aria-label="Tautan kaki" className="flex flex-wrap gap-x-5 gap-y-2 text-muted">
            <Link href="/templates" className="hover:text-foreground">Katalog template</Link>
            <Link href="/panduan" className="hover:text-foreground">Panduan</Link>
            <Link href="/verifikasi" className="hover:text-foreground">Verifikasi PDF</Link>
            <Link href="/login" className="hover:text-foreground">Masuk</Link>
            <Link href="/register" className="hover:text-foreground">Daftar</Link>
          </nav>
        </div>
      </footer>
    </div>
  );
}
