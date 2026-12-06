"use client";

// Ilustrasi beranda: tumpukan halaman skripsi (sampul, daftar isi, bab) yang mengambang halus.
// Dibuat dari elemen sederhana (garis teks), bukan gambar bergaya AI.
import { motion } from "motion/react";

const line = (w: string, k: number) => <div key={k} className="h-1.5 rounded-full bg-[#1b2433]/12" style={{ width: w }} />;

function Page({ children, className, delay, rotate }: { children: React.ReactNode; className: string; delay: number; rotate: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 30, rotate: 0 }}
      animate={{ opacity: 1, y: [0, -8, 0], rotate }}
      transition={{ opacity: { duration: 0.5, delay }, rotate: { type: "spring", stiffness: 120, damping: 14, delay }, y: { duration: 6, repeat: Infinity, ease: "easeInOut", delay: delay + 0.6 } }}
      className={`absolute aspect-[210/297] w-52 rounded-lg border-2 border-ink bg-surface p-5 shadow-[6px_6px_0_#121212] ${className}`}
    >
      {children}
    </motion.div>
  );
}

export function HeroVisual() {
  return (
    <div aria-hidden className="relative mx-auto h-[22rem] w-full max-w-md">
      <Page className="left-2 top-10" delay={0.1} rotate={-8}>
        <div className="mx-auto mt-6 h-2 w-20 rounded-full bg-[#1b2433]/25" />
        <div className="mx-auto mt-2 h-2 w-28 rounded-full bg-[#1b2433]/25" />
        <div className="mx-auto mt-8 grid size-12 place-items-center rounded-full border-2 border-accent/30" />
        <div className="mt-10 space-y-1.5">{["60%", "50%", "40%"].map((w, k) => <div key={k} className="mx-auto h-1.5 rounded-full bg-[#1b2433]/12" style={{ width: w }} />)}</div>
      </Page>
      <Page className="left-1/2 top-2 -translate-x-1/2" delay={0.25} rotate={2}>
        <p className="text-center text-[9px] font-bold tracking-wide text-foreground/70">DAFTAR ISI</p>
        <div className="mt-3 space-y-2">
          {["BAB I", "1.1", "1.2", "BAB II", "2.1", "BAB III"].map((t, k) => (
            <div key={k} className="flex items-center gap-1.5 text-[7px] text-foreground/60" style={{ paddingLeft: t.startsWith("BAB") ? 0 : 8 }}>
              <span className="font-semibold">{t}</span>
              <span className="h-px flex-1 border-b border-dotted border-foreground/25" />
              <span>{k + 1}</span>
            </div>
          ))}
        </div>
      </Page>
      <Page className="right-2 top-16" delay={0.4} rotate={9}>
        <p className="text-center text-[8px] font-bold text-foreground/70">BAB I<br />PENDAHULUAN</p>
        <div className="mt-4 space-y-1.5">{["100%", "100%", "92%", "100%", "70%"].map(line)}</div>
        <div className="mt-3 space-y-1.5">{["100%", "100%", "85%"].map(line)}</div>
        <span className="mt-4 inline-block rounded-full border-2 border-ink bg-pop-lime px-2 py-0.5 text-[8px] font-bold text-ink">✓ Sesuai pedoman</span>
      </Page>
    </div>
  );
}
