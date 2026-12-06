import { BookOpenText, FileCheck2, Quote, ScrollText } from "lucide-react";
import type { ReactNode } from "react";

const POINTS = [
  { icon: ScrollText, title: "Template dari pedoman resmi", text: "Format disusun dari peraturan prodi, fakultas, dan universitas." },
  { icon: FileCheck2, title: "PDF rapi tanpa mengatur format", text: "Margin, spasi, penomoran, dan daftar isi diatur otomatis." },
  { icon: Quote, title: "Sitasi & daftar pustaka otomatis", text: "Tempel BibTeX dari Google Scholar, kutip, selesai." },
];

export function AuthShell({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="grid flex-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
      <div className="flex items-center justify-center px-5 py-12 sm:px-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2">
            <span aria-hidden className="sticker grid size-9 -rotate-6 place-items-center rounded-lg bg-pop-yellow text-ink"><BookOpenText className="size-4.5" /></span>
            <span className="font-display text-[1.1rem] text-ink">USK <span className="text-accent">Academic Writer</span></span>
          </div>
          <h1 className="font-display text-3xl font-semibold">{title}</h1>
          <div className="mt-6">{children}</div>
          <p className="mt-8 text-center text-sm text-muted">
            Ingin tahu prodi Anda sudah didukung? <a href="/templates" className="font-medium text-accent hover:underline">Lihat katalog template</a>
          </p>
        </div>
      </div>

      <aside aria-hidden className="halftone relative hidden overflow-hidden border-l-2 border-ink bg-pop-cyan px-12 py-14 text-ink lg:flex lg:flex-col lg:justify-between">
        <p className="text-sm font-medium tracking-wide text-ink/75">Platform penulisan karya ilmiah</p>
        <div className="max-w-md space-y-8">
          <h2 className="font-display text-[2.2rem] leading-tight">Fokus pada isi penelitian. Format mengikuti pedoman kampus.</h2>
          <ul className="space-y-5">
            {POINTS.map(({ icon: Icon, title, text }) => (
              <li key={title} className="flex gap-3">
                <span className="grid size-9 shrink-0 place-items-center rounded-md bg-surface border-2 border-ink shadow-[2px_2px_0_#121212]"><Icon className="size-4.5" /></span>
                <span>
                  <span className="block font-medium">{title}</span>
                  <span className="block text-sm text-ink/75">{text}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
        {/* Sketsa halaman skripsi: garis judul, bab, dan paragraf (tanpa ilustrasi bergaya). */}
        <div className="pointer-events-none absolute -bottom-24 -right-16 w-72 rotate-[-6deg] rounded-sm bg-[#faf8f3] p-7 opacity-[0.08]">
          <div className="mx-auto mb-2 h-2 w-16 bg-[#1b2433]" />
          <div className="mx-auto mb-6 h-2 w-40 bg-[#1b2433]" />
          {Array.from({ length: 14 }, (_, i) => <div key={i} className="mb-2 h-1.5 bg-[#1b2433]" style={{ width: i % 5 === 4 ? "60%" : "100%" }} />)}
        </div>
        <p className="text-xs text-ink/60">Untuk kampus di Aceh dan seluruh Indonesia</p>
      </aside>
    </main>
  );
}
