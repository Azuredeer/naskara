"use client";

import { useEffect, useId, useRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import type { Tone } from "@/lib/format";

const TONES: Record<Tone, string> = {
  gray: "bg-zinc-100 text-zinc-700 border-zinc-200",
  amber: "bg-amber-50 text-amber-800 border-amber-200",
  blue: "bg-sky-50 text-sky-800 border-sky-200",
  green: "bg-emerald-50 text-emerald-800 border-emerald-200",
  purple: "bg-violet-50 text-violet-800 border-violet-200",
  red: "bg-red-50 text-red-800 border-red-200",
};

export function Badge({ tone = "gray", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center whitespace-nowrap rounded-full border px-2 py-0.5 text-xs font-medium ${TONES[tone]}`}>
      {children}
    </span>
  );
}

type Variant = "primary" | "secondary" | "danger" | "ghost";
const VARIANTS: Record<Variant, string> = {
  primary: "bg-accent text-white hover:opacity-90 border-transparent",
  secondary: "bg-surface border-border hover:bg-background",
  danger: "bg-surface border-danger/40 text-danger hover:bg-danger/5",
  ghost: "border-transparent hover:bg-background",
};

export function Button({
  variant = "secondary",
  size = "md",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: "sm" | "md" }) {
  const pad = size === "sm" ? "px-2.5 py-1 text-xs" : "px-3.5 py-1.5 text-sm";
  return (
    <button
      type="button"
      {...props}
      className={`inline-flex items-center justify-center gap-1.5 rounded-md border font-medium disabled:cursor-not-allowed disabled:opacity-50 ${pad} ${VARIANTS[variant]} ${className}`}
    />
  );
}

export function Card({ title, actions, children, className = "" }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-lg border border-border bg-surface ${className}`}>
      {(title || actions) && (
        <header className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
          <h2 className="font-semibold">{title}</h2>
          <div className="flex flex-wrap gap-2">{actions}</div>
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  );
}

export function ErrorBox({ children }: { children: ReactNode }) {
  if (!children) return null;
  return (
    <p role="alert" className="rounded-md border border-danger/30 bg-danger/5 px-3 py-2 text-sm text-danger">
      {children}
    </p>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return <p className="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900">{children}</p>;
}

export function Loading({ label = "Memuat…" }: { label?: string }) {
  return <p className="py-6 text-center text-sm text-muted">{label}</p>;
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="rounded-md border border-dashed border-border px-4 py-8 text-center text-sm text-muted">{children}</p>;
}

export function Field({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <label className="block space-y-1">
      <span className="flex justify-between gap-2 text-sm font-medium">
        {label}
        {hint && <span className="font-normal text-muted">{hint}</span>}
      </span>
      {children}
    </label>
  );
}

// Tanpa lebar: dipakai filter yang lebarnya mengikuti isi.
export const inputBase =
  "rounded-md border border-border bg-surface px-3 py-1.5 text-sm outline-none focus:border-accent focus:ring-2 focus:ring-accent/20 disabled:bg-background";
export const inputClass = `w-full ${inputBase}`;

export function Dialog({
  open,
  onClose,
  title,
  children,
  wide = false,
  full = false,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  wide?: boolean;
  full?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  // Next.js menyimpan halaman sebelumnya tersembunyi (React Activity) tanpa unmount. Dialog modal yang
  // tetap terbuka membuat halaman baru tidak dapat diklik, jadi tutup saat efek dibersihkan.
  useEffect(() => {
    const d = ref.current;
    return () => {
      if (d?.open) d.close();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onClose={onClose}
      className={`m-auto w-[calc(100%-2rem)] ${full ? "max-w-6xl" : wide ? "max-w-3xl" : "max-w-lg"} rounded-lg border border-border bg-surface p-0 text-foreground shadow-xl backdrop:bg-black/30`}
    >
      {open && (
        <div>
          <header className="flex items-center justify-between border-b border-border px-5 py-3">
            <h2 id={titleId} className="font-semibold">{title}</h2>
            <button type="button" onClick={onClose} className="text-muted hover:text-foreground" aria-label="Tutup">
              ✕
            </button>
          </header>
          <div className={full ? "px-2 py-2" : "max-h-[75vh] overflow-y-auto px-5 py-4"}>{children}</div>
        </div>
      )}
    </dialog>
  );
}

export function Tabs<T extends string>({ tabs, value, onChange }: { tabs: { id: T; label: ReactNode }[]; value: T; onChange: (t: T) => void }) {
  return (
    <div role="tablist" className="flex gap-1 border-b border-border">
      {tabs.map((t) => (
        <button
          key={t.id}
          role="tab"
          type="button"
          aria-selected={value === t.id}
          onClick={() => onChange(t.id)}
          className={`-mb-px border-b-2 px-3 py-2 text-sm ${value === t.id ? "border-accent font-medium text-accent" : "border-transparent text-muted hover:text-foreground"}`}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}
