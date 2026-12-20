"use client";

// Animasi bersama (pustaka motion). Semua animasi mengikuti pengaturan "kurangi gerakan" perangkat pengguna
// (MotionConfig reducedMotion="user"), jadi aman bagi yang sensitif terhadap gerakan.
// Performa: komponen memakai `m.*` (ringan) dan fitur animasi dimuat terpisah lewat LazyMotion setelah halaman
// tampil, sehingga tidak menambah JavaScript awal setiap halaman. `strict`: `motion.*` penuh tidak boleh dipakai.
import { AnimatePresence, LazyMotion, MotionConfig, type Transition } from "motion/react";
import * as m from "motion/react-m";
import { ChevronRight } from "lucide-react";
import { useId, useState, type ReactNode } from "react";

// Satu kurva untuk semua gerak (ease-out lembut, tanpa membal). Nama lama dipertahankan agar pemakai tidak berubah.
export const EASE = [0.22, 1, 0.36, 1] as const;
export const spring: Transition = { duration: 0.2, ease: EASE };
export const softSpring: Transition = { duration: 0.35, ease: EASE };

const loadFeatures = () => import("./motion-features").then((mod) => mod.default);

export function MotionProvider({ children }: { children: ReactNode }) {
  return (
    <LazyMotion features={loadFeatures} strict>
      <MotionConfig reducedMotion="user" transition={softSpring}>{children}</MotionConfig>
    </LazyMotion>
  );
}

/** Bagian yang bisa dibuka-tutup dengan animasi tinggi; status disimpan di localStorage (opsional). */
export function Collapsible({ title, meta, storageKey, defaultOpen = true, children, className = "" }: {
  title: ReactNode;
  meta?: ReactNode;
  storageKey?: string;
  defaultOpen?: boolean;
  children: ReactNode;
  className?: string;
}) {
  const id = useId();
  // Status tersimpan dibaca saat inisialisasi (komponen ini dipakai di bagian yang dirender di peramban).
  const [open, setOpen] = useState(() => {
    if (!storageKey || typeof window === "undefined") return defaultOpen;
    const v = window.localStorage.getItem(storageKey);
    return v === null ? defaultOpen : v === "1";
  });
  function toggle() {
    setOpen((o) => {
      if (storageKey) window.localStorage.setItem(storageKey, o ? "0" : "1");
      return !o;
    });
  }
  return (
    <div className={className}>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        onClick={toggle}
        className="group flex w-full items-center gap-1.5 rounded-lg px-2 py-1.5 text-left hover:bg-subtle"
      >
        <m.span animate={{ rotate: open ? 90 : 0 }} transition={spring} className="grid place-items-center text-muted">
          <ChevronRight aria-hidden className="size-3.5" />
        </m.span>
        <span className="flex-1 text-xs font-medium text-muted group-hover:text-foreground">{title}</span>
        {meta}
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <m.div
            id={id}
            key="content"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={spring}
            className="overflow-hidden"
          >
            <div className="pb-1 pt-0.5">{children}</div>
          </m.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/** Tampilan isi yang muncul halus (fade + naik sedikit), untuk halaman/kartu. */
export function FadeIn({ children, delay = 0, className = "" }: { children: ReactNode; delay?: number; className?: string }) {
  return (
    <m.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ ...softSpring, delay }} className={className}>
      {children}
    </m.div>
  );
}
