import { ArrowRight, Check } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { HeroVisual } from "@/components/landing/hero-visual";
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

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <Suspense fallback={<div className="h-16 border-b-2 border-ink" />}>
        <PublicHeader />
      </Suspense>
      <main className="flex-1">
        <section className="mx-auto grid max-w-6xl items-center gap-12 px-6 pb-16 pt-14 lg:grid-cols-[1.1fr_1fr] lg:pt-20">
          <div>
            <p className="text-sm font-semibold text-muted">Untuk mahasiswa FMIPA USK, dan kampus lain menyusul</p>
            <h1 className="mt-4 font-display text-[2.6rem] leading-[1.08] sm:text-[3.4rem]">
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
              <Link href="/register" className="brutal-hover inline-flex h-12 items-center gap-2 rounded-full border-2 border-ink bg-pop-yellow px-6 font-bold text-ink shadow-card">
                Daftar gratis <ArrowRight aria-hidden className="size-4" />
              </Link>
              <Link href="/templates" className="brutal-hover inline-flex h-12 items-center rounded-full border-2 border-ink bg-surface px-6 font-bold text-ink shadow-card">
                Cek template prodimu
              </Link>
            </div>
          </div>
          <HeroVisual />
        </section>

        <section aria-labelledby="how" className="border-y-2 border-ink bg-surface">
          <div className="mx-auto max-w-6xl px-6 py-14">
            <h2 id="how" className="font-display text-3xl">Cara pakainya</h2>
            <ol className="mt-8 grid gap-8 md:grid-cols-3">
              {STEPS.map((s) => (
                <li key={s.n} className="flex gap-4">
                  <span className="grid size-10 shrink-0 place-items-center rounded-full border-2 border-ink font-display text-lg">{s.n}</span>
                  <span>
                    <span className="block font-semibold">{s.title}</span>
                    <span className="mt-1 block text-sm text-muted">{s.text}</span>
                  </span>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-6 py-16">
          <div className="flex flex-col items-start justify-between gap-6 rounded-2xl border-2 border-ink bg-surface px-8 py-8 shadow-pop md:flex-row md:items-center">
            <div>
              <p className="font-display text-2xl">Prodimu sudah ada?</p>
              <p className="mt-1 text-muted">Lihat daftar template per fakultas dan program studi.</p>
            </div>
            <Link href="/templates" className="brutal-hover inline-flex h-11 items-center gap-2 rounded-full border-2 border-ink bg-pop-yellow px-5 font-bold text-ink shadow-card">
              Buka katalog <ArrowRight aria-hidden className="size-4" />
            </Link>
          </div>
        </section>
      </main>
      <footer className="border-t-2 border-ink py-6 text-center text-xs text-muted">USK Academic Writer</footer>
    </div>
  );
}
