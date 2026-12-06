"use client";

// Animasi bersama (pustaka motion). Semua animasi mengikuti pengaturan "kurangi gerakan" perangkat pengguna
// (MotionConfig reducedMotion="user"), jadi aman bagi yang sensitif terhadap gerakan.
import { AnimatePresence, motion, MotionConfig, type Transition } from "motion/react";
import { ChevronRight } from "lucide-react";
import { useId, useState, type ReactNode } from "react";

export const spring: Transition = { type: "spring", stiffness: 420, damping: 34, mass: 0.8 };
export const softSpring: Transition = { type: "spring", stiffness: 260, damping: 30 };

export function MotionProvider({ children }: { children: ReactNode }) {
  return <MotionConfig reducedMotion="user" transition={softSpring}>{children}</MotionConfig>;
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
        <motion.span animate={{ rotate: open ? 90 : 0 }} transition={spring} className="grid place-items-center text-muted">
          <ChevronRight aria-hidden className="size-3.5" />
        </motion.span>
        <span className="flex-1 text-[11px] font-semibold uppercase tracking-wider text-muted group-hover:text-foreground">{title}</span>
        {meta}
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            id={id}
            key="content"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={spring}
            className="overflow-hidden"
          >
            <div className="pb-1 pt-0.5">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/** Tampilan isi yang muncul halus (fade + naik sedikit), untuk halaman/kartu. */
export function FadeIn({ children, delay = 0, className = "" }: { children: ReactNode; delay?: number; className?: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ ...softSpring, delay }} className={className}>
      {children}
    </motion.div>
  );
}
