"use client";

// Demo cara kerja di beranda: jendela aplikasi tiruan yang memutar alur sebenarnya (pilih template → tulis →
// sisipkan persamaan & tabel → unduh PDF). Langkah maju sendiri dan bisa diklik; berhenti saat kursor di atasnya
// atau saat "kurangi gerakan" aktif. Isinya disusun dari elemen sederhana, bukan tangkapan layar.
import { AnimatePresence, useReducedMotion } from "motion/react";
import * as m from "motion/react-m";
import { Check } from "lucide-react";
import { useEffect, useState } from "react";

const STEPS = [
  { title: "Pilih template prodimu", text: "Template disusun dari pedoman resmi. Bab dan subjudul wajib langsung tersedia." },
  { title: "Tulis isinya", text: "Ketik seperti di pengolah kata. Di sebelahnya, preview A4 mengikuti format pedoman." },
  { title: "Sisipkan persamaan & tabel", text: "Isi kotak pecahan dan pangkat secara langsung; pilih gaya garis tabel. Nomor dibuat per bab." },
  { title: "Unduh PDF", text: "Draf kapan saja untuk pembimbing; PDF final setelah semua bagian lengkap." },
];
const STEP_MS = 5200;

export function ProductDemo() {
  const [step, setStep] = useState(0);
  const [paused, setPaused] = useState(false);
  const reduce = useReducedMotion();

  useEffect(() => {
    if (paused || reduce) return;
    const t = setTimeout(() => setStep((s) => (s + 1) % STEPS.length), STEP_MS);
    return () => clearTimeout(t);
  }, [step, paused, reduce]);

  return (
    <section aria-labelledby="demo" className="border-y border-border bg-surface">
      <div className="mx-auto grid max-w-6xl items-center gap-12 px-6 py-24 lg:grid-cols-[0.8fr_1.2fr]">
        <div>
          <h2 id="demo" className="font-display text-3xl sm:text-4xl">Lihat cara kerjanya</h2>
          <ol className="mt-8 space-y-2" onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)}>
            {STEPS.map((s, i) => (
              <li key={s.title}>
                <button type="button" onClick={() => setStep(i)} aria-current={i === step ? "step" : undefined}
                  className={`relative flex w-full gap-4 overflow-hidden rounded-lg p-3 text-left transition-colors ${i === step ? "bg-subtle" : "hover:bg-hover"}`}>
                  <span className={`grid size-7 shrink-0 place-items-center rounded-md font-mono text-xs tabular-nums transition-colors ${i === step ? "bg-accent text-white" : "bg-subtle text-muted"}`}>{i + 1}</span>
                  <span>
                    <span className="block font-medium">{s.title}</span>
                    {i === step && <span className="mt-1 block text-sm text-muted">{s.text}</span>}
                  </span>
                  {i === step && !paused && !reduce && (
                    <m.span key={step} aria-hidden className="absolute bottom-0 left-0 h-0.5 bg-accent/60"
                      initial={{ width: "0%" }} animate={{ width: "100%" }} transition={{ duration: STEP_MS / 1000, ease: "linear" }} />
                  )}
                </button>
              </li>
            ))}
          </ol>
        </div>

        <div aria-hidden className="overflow-hidden rounded-xl border border-border bg-surface shadow-[0_1px_2px_rgb(31_27_22/0.05),0_16px_40px_rgb(31_27_22/0.08)]">
          <div className="flex items-center gap-1.5 border-b border-border bg-hover px-3 py-2">
            {[0, 1, 2].map((c) => <span key={c} className="size-2.5 rounded-full bg-border-strong" />)}
            <span className="ml-3 truncate text-xs font-medium text-muted">Naskara · Laporan Tugas Akhir</span>
          </div>
          <div className="relative h-[21rem] sm:h-[22rem]">
            <AnimatePresence mode="wait">
              <m.div key={step} className="absolute inset-0" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}>
                {step === 0 && <TemplateScene />}
                {step === 1 && <WriteScene />}
                {step === 2 && <InsertScene />}
                {step === 3 && <PdfScene />}
              </m.div>
            </AnimatePresence>
          </div>
        </div>
      </div>
    </section>
  );
}

const Bar = ({ w, className = "bg-foreground/12" }: { w: string; className?: string }) => <div className={`h-1.5 rounded-full ${className}`} style={{ width: w }} />;

function TemplateScene() {
  const items = ["Skripsi (S1) · Fakultas Teknik", "Laporan Tugas Akhir (D3) · Politeknik", "Tesis (S2) · Pascasarjana"];
  return (
    <div className="grid h-full place-items-center p-6">
      <div className="w-full max-w-sm rounded-xl border border-border bg-surface p-4 shadow-card">
        <p className="font-medium">Dokumen baru</p>
        <p className="mt-3 text-xs font-medium text-muted">Template</p>
        <div className="mt-1.5 space-y-1.5">
          {items.map((t, i) => (
            <m.div key={t} className="flex items-center gap-2 rounded-lg border px-3 py-2 text-sm"
              initial={{ borderColor: "#e4e0d8", backgroundColor: "#ffffff" }}
              animate={i === 0 ? { borderColor: "#24439b", backgroundColor: "#e9eef9" } : {}}
              transition={{ delay: 1.1, duration: 0.3 }}>
              <span className="grid size-4 place-items-center rounded-full border border-border-strong">
                {i === 0 && <m.span className="size-1.5 rounded-full bg-accent" initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ delay: 1.1 }} />}
              </span>
              {t}
            </m.div>
          ))}
        </div>
        <m.div className="mt-4 rounded-lg bg-accent py-2 text-center text-sm font-medium text-white"
          initial={{ scale: 1 }} animate={{ scale: [1, 0.97, 1] }} transition={{ delay: 2.4, duration: 0.3 }}>Buat</m.div>
        <m.p className="mt-3 flex items-center justify-center gap-1.5 text-xs text-muted" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 2.9 }}>
          <Check aria-hidden className="size-3.5 shrink-0 text-teal" strokeWidth={2} /> Bagian wajib disiapkan: sampul, pengesahan, abstrak, bab, daftar pustaka…
        </m.p>
      </div>
    </div>
  );
}

const SENTENCE = "Penelitian ini bertujuan menganalisis pengaruh suhu terhadap laju reaksi enzim.";

function WriteScene() {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (n >= SENTENCE.length) return;
    const t = setTimeout(() => setN((x) => x + 1), 38);
    return () => clearTimeout(t);
  }, [n]);
  const typed = SENTENCE.slice(0, n);
  return (
    <div className="grid h-full grid-cols-[6.5rem_1fr_9rem] sm:grid-cols-[8rem_1fr_11rem]">
      <div className="space-y-1 border-r border-border/10 p-2 text-[10px]">
        {["Sampul", "Abstrak", "BAB I", "1.1 Latar Belakang", "1.2 Rumusan", "BAB II"].map((t, i) => (
          <div key={t} className={`truncate rounded px-1.5 py-1 ${i === 3 ? "bg-accent-soft font-medium text-accent" : "text-muted"} ${t.startsWith("1.") ? "pl-3" : ""}`}>{t}</div>
        ))}
      </div>
      <div className="p-4">
        <div className="mb-3 flex gap-1">{["B", "I", "H2", "“”", "+"].map((t) => <span key={t} className="rounded border border-border px-1.5 text-[10px] font-medium text-muted">{t}</span>)}</div>
        <p className="font-serif text-sm font-bold">1.1 Latar Belakang</p>
        <p className="mt-2 font-serif text-[14px] leading-relaxed">{typed}<span className="ml-px inline-block h-3.5 w-0.5 translate-y-0.5 animate-pulse bg-accent" /></p>
      </div>
      <div className="grid place-items-center border-l border-border/10 bg-subtle p-3">
        <div className="light-scope aspect-[210/297] w-full rounded border border-border-strong bg-white py-3 pl-[16%] pr-[11%] shadow-sm">
          <p className="text-[6px] font-bold">1.1 Latar Belakang</p>
          <p className="mt-1 text-justify font-serif text-[5px] leading-[1.9] indent-2">{typed}</p>
          <p className="mt-auto pt-24 text-right text-[5px]">1</p>
        </div>
      </div>
    </div>
  );
}

function InsertScene() {
  return (
    <div className="grid h-full content-center gap-5 p-6">
      <div className="rounded-xl border border-border bg-surface p-3">
        <p className="text-[11px] font-medium text-muted">Persamaan · Isi langsung</p>
        <div className="mt-6 flex items-center justify-between font-serif text-xl">
          <span className="flex items-center gap-2">
            <span className="italic">k</span> = <span className="italic">A</span>
            <span className="italic">e</span>
            <sup className="-translate-y-3 inline-flex items-center gap-0.5 text-sm">
              −
              <span className="inline-flex flex-col items-center">
                <Box delay={0.6}>E<sub>a</sub></Box>
                <span className="h-px w-full bg-foreground" />
                <Box delay={1.4}>RT</Box>
              </span>
            </sup>
          </span>
          <span className="font-sans text-sm">(2.1)</span>
        </div>
      </div>
      <div className="rounded-xl border border-border bg-surface p-3">
        <p className="text-center text-[11px]"><b>Tabel 2.1</b> Laju reaksi pada berbagai suhu</p>
        <table className="mx-auto mt-2 w-4/5 text-[11px]">
          <thead><tr className="border-y border-border">{["Suhu (°C)", "Laju (mM/s)"].map((h) => <th key={h} className="py-1">{h}</th>)}</tr></thead>
          <tbody className="border-b border-border">
            {[["25", "0,12"], ["35", "0,27"], ["45", "0,41"]].map((r, i) => (
              <m.tr key={r[0]} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 2.2 + i * 0.35 }} className="text-center">
                <td className="py-0.5">{r[0]}</td><td>{r[1]}</td>
              </m.tr>
            ))}
          </tbody>
        </table>
        <div className="mt-2 flex justify-center gap-1 text-[10px]">
          {["Tiga garis", "Satu garis", "Semua garis"].map((t, i) => (
            <span key={t} className={`rounded-full border px-2 py-0.5 ${i === 0 ? "border-accent/30 bg-accent-soft font-medium text-accent" : "border-border text-muted"}`}>{t}</span>
          ))}
        </div>
      </div>
    </div>
  );
}

function Box({ children, delay }: { children: React.ReactNode; delay: number }) {
  return (
    <m.span className="grid h-5 min-w-5 place-items-center rounded border-2 border-dashed px-0.5 not-italic"
      initial={{ borderColor: "#24439b" }} animate={{ borderColor: "rgba(0,0,0,0)" }} transition={{ delay: delay + 0.3 }}>
      <m.span className="italic" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay }}>{children}</m.span>
    </m.span>
  );
}

function PdfScene() {
  return (
    <div className="flex h-full items-center justify-center gap-6 p-6">
      <div className="relative h-56 w-40">
        {[0, 1, 2].map((i) => (
          <m.div key={i} className="absolute inset-0 rounded-md border border-border bg-white p-3 shadow-card"
            initial={{ x: 0, y: 0, rotate: 0 }} animate={{ x: (2 - i) * 10, y: (2 - i) * -8, rotate: (2 - i) * 3 }} transition={{ delay: 0.3 + i * 0.06, duration: 0.45, ease: [0.22, 1, 0.36, 1] }}>
            <Bar w="55%" className="mx-auto bg-foreground/25" />
            <div className="mt-3 space-y-1.5">{["100%", "100%", "88%", "100%", "64%"].map((w, k) => <Bar key={k} w={w} />)}</div>
          </m.div>
        ))}
        <m.span className="absolute -right-4 -top-4 rounded-md bg-danger px-2 py-0.5 font-mono text-xs font-medium text-white"
          initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 1, duration: 0.3, ease: [0.22, 1, 0.36, 1] }}>PDF</m.span>
      </div>
      <div className="w-44 space-y-2 text-xs">
        <p className="font-medium">Kelengkapan</p>
        {["Semua bab terisi", "Data dokumen lengkap", "Tidak ada teks melewati margin"].map((t, i) => (
          <m.p key={t} className="flex items-center gap-2" initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 1.4 + i * 0.4 }}>
            <Check aria-hidden className="size-3.5 shrink-0 text-teal" strokeWidth={2} />{t}
          </m.p>
        ))}
        <m.div className="!mt-4 rounded-lg bg-accent py-1.5 text-center font-medium text-white"
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 2.8 }}>Unduh PDF</m.div>
      </div>
    </div>
  );
}
