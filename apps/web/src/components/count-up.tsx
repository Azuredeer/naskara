"use client";

// Angka yang "menghitung naik" saat muncul (statistik dashboard). Tanpa animasi bila pengguna memilih kurangi gerakan.
import { animate, useReducedMotion } from "motion/react";
import { useEffect, useRef } from "react";

export function CountUp({ value, className = "" }: { value: number; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const reduce = useReducedMotion();
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (reduce) {
      el.textContent = String(value);
      return;
    }
    const controls = animate(0, value, { duration: 0.9, ease: [0.16, 1, 0.3, 1], onUpdate: (v) => { el.textContent = String(Math.round(v)); } });
    return () => controls.stop();
  }, [value, reduce]);
  return <span ref={ref} className={`tabular-nums ${className}`}>{value}</span>;
}
