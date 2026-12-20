"use client";

// Ilustrasi kecil beranimasi untuk kartu tutorial. Dibuat dari elemen sederhana (garis teks, kotak) dengan gaya
// yang sama seperti ilustrasi beranda; berulang pelan dan berhenti bila "kurangi gerakan" aktif.
import * as m from "motion/react-m";

const loop = (duration: number, delay = 0) => ({ duration, delay, repeat: Infinity, repeatDelay: 0.8, ease: "easeInOut" as const });

function Frame({ children }: { children: React.ReactNode }) {
  return <div aria-hidden className="relative flex h-32 items-center justify-center overflow-hidden">{children}</div>;
}

function Paper({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`relative aspect-[210/297] w-20 rounded-md border border-border bg-surface p-2 shadow-card ${className}`}>{children}</div>;
}

const Line = ({ w, className = "" }: { w: string; className?: string }) => <div className={`h-1 rounded-full bg-ink/15 ${className}`} style={{ width: w }} />;

/** Selamat datang: tumpukan halaman yang tersusun. */
export function WelcomeIllustration() {
  return (
    <Frame>
      {[-12, 0, 12].map((r, i) => (
        <m.div key={i} className="absolute" initial={{ y: 40, opacity: 0, rotate: 0 }} animate={{ y: 0, opacity: 1, rotate: r }}
          transition={{ type: "spring", stiffness: 160, damping: 14, delay: 0.1 + i * 0.12 }} style={{ x: (i - 1) * 46 }}>
          <Paper>
            <Line w="60%" className="mx-auto" />
            <div className="mt-2 space-y-1">{["100%", "90%", "100%", "70%"].map((w, k) => <Line key={k} w={w} />)}</div>
          </Paper>
        </m.div>
      ))}
    </Frame>
  );
}

/** Mengetik: baris teks muncul satu per satu, kursor berkedip. */
export function TypingIllustration() {
  const widths = ["92%", "100%", "84%", "64%"];
  return (
    <Frame>
      <Paper className="w-28">
        <p className="text-center text-[6px] font-bold">BAB I<br />PENDAHULUAN</p>
        <div className="mt-2 space-y-1">
          {widths.map((w, i) => (
            <m.div key={i} className="h-1 origin-left rounded-full bg-ink/25" style={{ width: w }}
              initial={{ scaleX: 0 }} animate={{ scaleX: [0, 1, 1] }} transition={loop(3.2, i * 0.5)} />
          ))}
        </div>
        <m.span className="absolute bottom-3 right-3 h-2.5 w-0.5 bg-accent" animate={{ opacity: [1, 0, 1] }} transition={{ duration: 1, repeat: Infinity }} />
      </Paper>
    </Frame>
  );
}

/** Persamaan: kotak pembilang & penyebut terisi. */
export function EquationIllustration() {
  return (
    <Frame>
      <div className="flex items-center gap-2 font-serif text-2xl text-ink">
        <span className="italic">x</span><span>=</span>
        <span className="inline-flex flex-col items-center">
          <m.span className="grid h-7 min-w-7 place-items-center rounded border-2 border-dashed px-1 text-lg"
            animate={{ borderColor: ["#2a3bdb", "#2a3bdb", "rgba(0,0,0,0)"] }} transition={loop(3)}>
            <m.span animate={{ opacity: [0, 0, 1] }} transition={loop(3)}>−b ± √D</m.span>
          </m.span>
          <span className="my-0.5 h-0.5 w-full bg-ink" />
          <m.span className="grid h-7 min-w-7 place-items-center rounded border-2 border-dashed px-1 text-lg"
            animate={{ borderColor: ["rgba(0,0,0,0.25)", "#2a3bdb", "rgba(0,0,0,0)"] }} transition={loop(3, 0.6)}>
            <m.span animate={{ opacity: [0, 0, 1] }} transition={loop(3, 0.6)}>2a</m.span>
          </m.span>
        </span>
      </div>
    </Frame>
  );
}

/** Kelengkapan: daftar periksa tercentang dan bilah progres terisi. */
export function ChecklistIllustration() {
  return (
    <Frame>
      <div className="w-44 space-y-1.5 rounded-lg border border-border bg-surface p-2.5 shadow-card">
        {["Judul", "BAB I", "Abstrak"].map((t, i) => (
          <div key={t} className="flex items-center gap-2 text-[10px]">
            <m.span className="grid size-3.5 place-items-center rounded-full border border-border text-[8px] font-bold"
              animate={{ backgroundColor: ["#ffffff", "#dcfce7", "#dcfce7"] }} transition={loop(3, i * 0.5)}>✓</m.span>
            {t}
          </div>
        ))}
        <div className="h-2 overflow-hidden rounded-full bg-subtle">
          <m.div className="h-full bg-accent" animate={{ width: ["20%", "100%", "100%"] }} transition={loop(3)} />
        </div>
      </div>
    </Frame>
  );
}

/** Preview → PDF: halaman bergeser keluar menjadi berkas PDF. */
export function PdfIllustration() {
  return (
    <Frame>
      <Paper className="absolute">
        <Line w="60%" className="mx-auto" />
        <div className="mt-2 space-y-1">{["100%", "100%", "80%"].map((w, k) => <Line key={k} w={w} />)}</div>
      </Paper>
      <m.div className="absolute" animate={{ x: [0, 70, 70], rotate: [0, 6, 6], opacity: [0, 1, 1] }} transition={loop(2.6)}>
        <Paper>
          <span className="absolute -right-2 -top-2 rounded border border-border bg-danger px-1 text-[8px] font-bold text-white">PDF</span>
          <Line w="60%" className="mx-auto" />
          <div className="mt-2 space-y-1">{["100%", "100%", "80%"].map((w, k) => <Line key={k} w={w} />)}</div>
        </Paper>
      </m.div>
    </Frame>
  );
}

/** Pustaka: kartu referensi masuk ke daftar pustaka. */
export function LibraryIllustration() {
  return (
    <Frame>
      <div className="relative h-24 w-40 rounded-lg border border-border bg-surface p-2 shadow-card">
        <p className="text-[8px] font-bold">DAFTAR PUSTAKA</p>
        {[0, 1, 2].map((i) => (
          <m.div key={i} className="mt-1.5 h-1.5 rounded-full bg-ink/20" style={{ width: `${90 - i * 12}%` }}
            animate={{ x: [-60, 0, 0], opacity: [0, 1, 1] }} transition={loop(3, i * 0.4)} />
        ))}
      </div>
    </Frame>
  );
}
