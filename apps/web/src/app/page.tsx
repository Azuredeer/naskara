import { ArrowRight, BookOpenCheck, FileDown, LayoutGrid, ListTree, PenLine, Quote } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { FadeIn } from "@/components/motion";
import { HeroVisual } from "@/components/landing/hero-visual";
import { PublicHeader } from "@/components/public-header";

const STEPS = [
  { icon: LayoutGrid, title: "Pilih template prodi", text: "Template disusun dari pedoman resmi prodi, fakultas, atau universitas Anda." },
  { icon: PenLine, title: "Tulis isinya saja", text: "Editor visual seperti biasa. Subjudul wajib, nomor, dan daftar isi sudah disiapkan." },
  { icon: FileDown, title: "Unduh PDF rapi", text: "Draf kapan saja untuk pembimbing; PDF final saat semuanya lengkap." },
];

const FEATURES = [
  { icon: BookOpenCheck, title: "Sesuai pedoman resmi", text: "Margin, huruf, spasi, dan penomoran diambil dari peraturan kampus — bukan tebakan.", wide: true },
  { icon: Quote, title: "Sitasi otomatis", text: "Tempel BibTeX/APA dari Google Scholar, kutip, daftar pustaka jadi sendiri." },
  { icon: ListTree, title: "Daftar isi hidup", text: "Ubah subjudul, daftar isi ikut berubah." },
  { icon: FileDown, title: "Pratinjau langsung", text: "Lihat perkiraan halaman sambil mengetik, sebelum membuat PDF.", wide: true },
];

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <Suspense fallback={<div className="h-16 border-b border-border" />}>
        <PublicHeader />
      </Suspense>
      <main className="flex-1">
        <section className="mx-auto grid max-w-6xl items-center gap-10 px-6 pb-16 pt-14 lg:grid-cols-[1.1fr_1fr] lg:pt-20">
          <div>
            <FadeIn>
              <p className="inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-xs font-medium text-muted shadow-card">
                <span className="size-1.5 rounded-full bg-teal" /> Untuk mahasiswa di Aceh & seluruh Indonesia
              </p>
            </FadeIn>
            <FadeIn delay={0.05}>
              <h1 className="mt-5 font-display text-[2.6rem] font-semibold leading-[1.08] tracking-tight sm:text-6xl">
                Skripsi rapi sesuai pedoman, <span className="text-accent underline decoration-teal/40 decoration-[6px] underline-offset-[6px]">tanpa ribet format.</span>
              </h1>
            </FadeIn>
            <FadeIn delay={0.1}>
              <p className="mt-5 max-w-xl text-lg text-muted">
                Fokus menulis penelitianmu. Margin, spasi, penomoran bab, daftar isi, dan daftar pustaka mengikuti template resmi prodi secara otomatis.
              </p>
            </FadeIn>
            <FadeIn delay={0.15} className="mt-8 flex flex-wrap gap-3">
              <Link href="/register" className="group inline-flex h-12 items-center gap-2 rounded-full bg-accent px-6 font-medium text-white shadow-pop transition-transform hover:bg-accent-hover active:scale-[0.97]">
                Mulai gratis <ArrowRight aria-hidden className="size-4 transition-transform group-hover:translate-x-0.5" />
              </Link>
              <Link href="/templates" className="inline-flex h-12 items-center gap-2 rounded-full border border-border bg-surface px-6 font-medium shadow-card transition-transform hover:bg-subtle active:scale-[0.97]">
                Lihat katalog template
              </Link>
            </FadeIn>
          </div>
          <HeroVisual />
        </section>

        <section aria-labelledby="how" className="mx-auto max-w-6xl px-6 py-14">
          <h2 id="how" className="font-display text-3xl font-semibold">Cara kerjanya</h2>
          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {STEPS.map(({ icon: Icon, title, text }, i) => (
              <FadeIn key={title} delay={i * 0.06}>
                <div className="h-full rounded-2xl border border-border bg-surface p-6 shadow-card">
                  <span className="flex items-center gap-3">
                    <span className="grid size-10 place-items-center rounded-xl bg-accent text-white"><Icon aria-hidden className="size-5" /></span>
                    <span className="font-display text-2xl font-semibold text-border-strong">0{i + 1}</span>
                  </span>
                  <p className="mt-4 font-semibold">{title}</p>
                  <p className="mt-1 text-sm text-muted">{text}</p>
                </div>
              </FadeIn>
            ))}
          </div>
        </section>

        <section aria-labelledby="features" className="mx-auto max-w-6xl px-6 py-14">
          <h2 id="features" className="font-display text-3xl font-semibold">Yang kamu dapat</h2>
          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {FEATURES.map(({ icon: Icon, title, text, wide }, i) => (
              <FadeIn key={title} delay={i * 0.05} className={wide ? "md:col-span-2" : ""}>
                <div className="h-full rounded-2xl border border-border bg-surface p-6 shadow-card transition-transform hover:-translate-y-1">
                  <Icon aria-hidden className="size-6 text-accent" />
                  <p className="mt-4 text-lg font-semibold">{title}</p>
                  <p className="mt-1 max-w-md text-sm text-muted">{text}</p>
                </div>
              </FadeIn>
            ))}
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-6 pb-20 pt-6">
          <div className="flex flex-col items-start justify-between gap-6 rounded-3xl bg-accent px-8 py-10 text-white md:flex-row md:items-center">
            <div>
              <p className="font-display text-3xl font-semibold">Prodimu sudah didukung?</p>
              <p className="mt-1 text-white/75">Cek katalog template per fakultas dan program studi.</p>
            </div>
            <Link href="/templates" className="inline-flex h-12 items-center gap-2 rounded-full bg-white px-6 font-medium text-accent transition-transform active:scale-[0.97]">
              Buka katalog <ArrowRight aria-hidden className="size-4" />
            </Link>
          </div>
        </section>
      </main>
      <footer className="border-t border-border py-6 text-center text-xs text-muted">USK Academic Writer · Platform penulisan karya ilmiah</footer>
    </div>
  );
}
