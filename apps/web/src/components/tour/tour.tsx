"use client";

// Tur pengenalan: sorotan yang berpindah halus ke elemen yang dijelaskan (atribut data-tour="..."), kartu penjelasan
// dengan ilustrasi animasi kecil, Kembali/Lanjut/Lewati, dan kendali keyboard (←/→, Esc).
// Tur tampil otomatis sekali per perangkat; tombol "Tutorial" di header memutarnya lagi (event usk:start-tour).
// Semua animasi mengikuti "kurangi gerakan" perangkat (MotionConfig reducedMotion="user" di layout).
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { X } from "lucide-react";
import { type ReactNode, useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

export type TourStep = {
  /** nilai atribut data-tour elemen yang disorot; kosong/tidak ditemukan = kartu di tengah layar */
  target?: string;
  title: string;
  body: ReactNode;
  illustration?: ReactNode;
};

export const TOUR_EVENT = "usk:start-tour";
const storageKey = (id: string) => `usk-tour:${id}:done`;
const PAD = 8;
const CARD_W = 360;

type Box = { x: number; y: number; w: number; h: number };

function findTarget(name?: string): HTMLElement | null {
  if (!name) return null;
  const all = Array.from(document.querySelectorAll<HTMLElement>(`[data-tour="${name}"]`));
  // Elemen tersembunyi (display:none, hidden) dilewati.
  return all.find((el) => el.getClientRects().length > 0 && el.getBoundingClientRect().width > 0) ?? null;
}

/** Mulai ulang tur dengan id tertentu (dipakai tombol Tutorial). */
export function startTour(id: string) {
  window.dispatchEvent(new CustomEvent(TOUR_EVENT, { detail: id }));
}

export function Tour({ id, steps, autoStart = true }: { id: string; steps: TourStep[]; autoStart?: boolean }) {
  const [index, setIndex] = useState<number | null>(null);
  const [box, setBox] = useState<Box | null>(null);
  const [viewport, setViewport] = useState({ w: 0, h: 0 });
  const nextBtn = useRef<HTMLButtonElement>(null);
  const step = index === null ? null : steps[index];

  const close = useCallback(() => {
    window.localStorage.setItem(storageKey(id), "1");
    setIndex(null);
  }, [id]);

  // Tampil otomatis pada kunjungan pertama (sedikit tertunda agar halaman selesai tersusun).
  useEffect(() => {
    if (!autoStart || window.localStorage.getItem(storageKey(id))) return;
    const t = setTimeout(() => setIndex(0), 900);
    return () => clearTimeout(t);
  }, [autoStart, id]);

  useEffect(() => {
    const onStart = (e: Event) => { if ((e as CustomEvent<string>).detail === id) setIndex(0); };
    window.addEventListener(TOUR_EVENT, onStart);
    return () => window.removeEventListener(TOUR_EVENT, onStart);
  }, [id]);

  // Ukur elemen sasaran; ikuti scroll & resize.
  useLayoutEffect(() => {
    if (!step) return;
    const el = findTarget(step.target);
    el?.scrollIntoView({ block: "center", inline: "nearest", behavior: "smooth" });
    const measure = () => {
      setViewport({ w: window.innerWidth, h: window.innerHeight });
      const r = findTarget(step.target)?.getBoundingClientRect();
      setBox(r ? { x: r.left - PAD, y: r.top - PAD, w: r.width + PAD * 2, h: r.height + PAD * 2 } : null);
    };
    measure();
    const t = setTimeout(measure, 350); // setelah scroll halus selesai
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", measure, true);
    return () => { clearTimeout(t); window.removeEventListener("resize", measure); window.removeEventListener("scroll", measure, true); };
  }, [step]);

  useEffect(() => {
    if (index === null) return;
    nextBtn.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
      if (e.key === "ArrowRight") setIndex((i) => (i !== null && i < steps.length - 1 ? i + 1 : i));
      if (e.key === "ArrowLeft") setIndex((i) => (i ? i - 1 : i));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [index, steps.length, close]);

  if (index === null || !step) return null;
  const last = index === steps.length - 1;

  // Posisi kartu: di bawah sasaran, di atasnya, di sampingnya (sasaran tinggi seperti sidebar), atau tengah layar.
  const cardW = Math.min(CARD_W, viewport.w - 24);
  const cardH = step.illustration ? 330 : 220; // perkiraan tinggi kartu
  const clampX = (x: number) => Math.min(Math.max(12, x), viewport.w - cardW - 12);
  const clampY = (y: number) => Math.min(Math.max(12, y), viewport.h - cardH - 12);
  let card: { left: number; top: number } | null = null;
  if (box && viewport.w) {
    const centeredX = clampX(box.x + box.w / 2 - cardW / 2);
    if (box.y + box.h + 12 + cardH < viewport.h) card = { left: centeredX, top: box.y + box.h + 12 };
    else if (box.y - 12 - cardH > 12) card = { left: centeredX, top: box.y - 12 - cardH };
    else if (box.x + box.w + 12 + cardW < viewport.w) card = { left: box.x + box.w + 12, top: clampY(box.y) };
    else if (box.x - 12 - cardW > 12) card = { left: box.x - 12 - cardW, top: clampY(box.y) };
  }

  return (
    <div className="fixed inset-0 z-[60]" aria-live="polite">
      {/* Latar gelap dengan lubang di sekitar sasaran */}
      <svg className="absolute inset-0 size-full" aria-hidden onClick={close}>
        <defs>
          <mask id={`tour-mask-${id}`}>
            <rect width="100%" height="100%" fill="white" />
            {box && (
              <m.rect initial={false} animate={{ x: box.x, y: box.y, width: box.w, height: box.h }}
                transition={{ type: "spring", stiffness: 260, damping: 30 }} rx={12} fill="black" />
            )}
          </mask>
        </defs>
        <rect width="100%" height="100%" fill="rgb(18 18 18 / 0.55)" mask={`url(#tour-mask-${id})`} />
      </svg>
      {box && (
        <m.div aria-hidden className="pointer-events-none absolute rounded-xl border-2 border-accent"
          initial={false} animate={{ left: box.x, top: box.y, width: box.w, height: box.h }}
          transition={{ type: "spring", stiffness: 260, damping: 30 }} />
      )}

      <AnimatePresence mode="wait">
        <m.div
          key={index}
          role="dialog"
          aria-modal="true"
          aria-labelledby={`tour-title-${id}`}
          initial={{ opacity: 0, y: 12, scale: 0.97 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: -8, scale: 0.98 }}
          transition={{ type: "spring", stiffness: 380, damping: 30 }}
          className="absolute overflow-hidden rounded-2xl border border-border bg-surface shadow-pop"
          style={card ? { left: card.left, top: card.top, width: cardW } : { left: "50%", top: "50%", width: cardW, translate: "-50% -50%" }}
        >
          {step.illustration && <div className="border-b border-border bg-subtle">{step.illustration}</div>}
          <div className="p-5">
            <div className="flex items-start justify-between gap-3">
              <h2 id={`tour-title-${id}`} className="font-display text-lg leading-tight">{step.title}</h2>
              <button type="button" onClick={close} aria-label="Tutup tutorial" className="-mr-1 -mt-1 grid size-7 shrink-0 place-items-center rounded-md text-muted hover:bg-subtle hover:text-foreground">
                <X aria-hidden className="size-4" />
              </button>
            </div>
            <div className="mt-2 text-sm leading-relaxed text-ink/80">{step.body}</div>
            <div className="mt-5 flex items-center gap-3">
              <div className="flex flex-1 gap-1.5" aria-label={`Langkah ${index + 1} dari ${steps.length}`}>
                {steps.map((_, i) => (
                  <span key={i} className={`h-1.5 rounded-full transition-[width,background-color] duration-200 ${i === index ? "w-5 bg-accent" : i < index ? "w-1.5 bg-foreground/40" : "w-1.5 bg-border-strong"}`} />
                ))}
              </div>
              {index > 0 ? (
                <button type="button" onClick={() => setIndex(index - 1)} className="rounded-full px-3 py-1.5 text-sm font-medium text-muted hover:bg-subtle hover:text-foreground">Kembali</button>
              ) : (
                <button type="button" onClick={close} className="rounded-full px-3 py-1.5 text-sm font-medium text-muted hover:bg-subtle hover:text-foreground">Lewati</button>
              )}
              <button ref={nextBtn} type="button" onClick={() => (last ? close() : setIndex(index + 1))}
                className="rounded-lg bg-accent px-4 py-1.5 text-sm font-medium text-white transition-colors hover:bg-accent-hover">
                {last ? "Selesai" : "Lanjut"}
              </button>
            </div>
          </div>
        </m.div>
      </AnimatePresence>
    </div>
  );
}
