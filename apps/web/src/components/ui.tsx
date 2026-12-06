"use client";

// Komponen dasar antarmuka (gaya "Academic navy"). Prinsip: teks selalu menyertai ikon, target klik ≥ 32px,
// fokus keyboard jelas, bahasa sederhana. API komponen dipertahankan agar semua halaman ikut seragam.
import { AlertCircle, AlertTriangle, CheckCircle2, Info, Loader2, X, type LucideIcon } from "lucide-react";
import { useEffect, useId, useRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import type { Tone } from "@/lib/format";

const TONES: Record<Tone, string> = {
  gray: "bg-subtle text-muted ring-border",
  amber: "bg-amber-50 text-amber-800 ring-amber-200",
  blue: "bg-accent-soft text-accent ring-accent/15",
  green: "bg-emerald-50 text-teal ring-emerald-200",
  purple: "bg-violet-50 text-violet-800 ring-violet-200",
  red: "bg-red-50 text-danger ring-red-200",
};

export function Badge({ tone = "gray", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${TONES[tone]}`}>
      {children}
    </span>
  );
}

type Variant = "primary" | "secondary" | "danger" | "ghost";
const VARIANTS: Record<Variant, string> = {
  primary: "bg-accent text-white shadow-card hover:bg-accent-hover border-transparent",
  secondary: "bg-surface border-border text-foreground shadow-card hover:bg-subtle hover:border-border-strong",
  danger: "bg-surface border-danger/30 text-danger hover:bg-red-50",
  ghost: "border-transparent text-foreground hover:bg-subtle",
};
const SIZES = { sm: "h-8 rounded-lg px-2.5 text-xs", md: "h-9 rounded-full px-4 text-sm", lg: "h-11 rounded-full px-6 text-sm" };

export function Button({
  variant = "secondary",
  size = "md",
  icon: Icon,
  className = "",
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: "sm" | "md" | "lg"; icon?: LucideIcon }) {
  return (
    <button
      type="button"
      {...props}
      className={`inline-flex shrink-0 items-center justify-center gap-1.5 border font-medium transition-[background-color,border-color,transform,box-shadow] duration-150 active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100 ${SIZES[size]} ${VARIANTS[variant]} ${className}`}
    >
      {Icon && <Icon aria-hidden className={size === "sm" ? "size-3.5" : "size-4"} strokeWidth={2} />}
      {children}
    </button>
  );
}

export function Card({ title, actions, children, className = "" }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-2xl border border-border bg-surface shadow-card ${className}`}>
      {(title || actions) && (
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-3.5">
          <h2 className="font-semibold">{title}</h2>
          <div className="flex flex-wrap gap-2">{actions}</div>
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

/** Judul halaman: serif untuk nuansa akademik, deskripsi singkat, dan tombol aksi utama di kanan. */
export function PageHeader({ title, description, actions, back }: { title: ReactNode; description?: ReactNode; actions?: ReactNode; back?: ReactNode }) {
  return (
    <div className="space-y-2">
      {back}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <h1 className="font-display text-[1.75rem] font-semibold leading-tight">{title}</h1>
          {description && <p className="mt-1 max-w-2xl text-sm text-muted">{description}</p>}
        </div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </div>
    </div>
  );
}

function Callout({ icon: Icon, className, role, children }: { icon: LucideIcon; className: string; role?: string; children: ReactNode }) {
  return (
    <div role={role} className={`flex gap-2.5 rounded-md border px-3.5 py-2.5 text-sm ${className}`}>
      <Icon aria-hidden className="mt-0.5 size-4 shrink-0" />
      <div className="min-w-0">{children}</div>
    </div>
  );
}

export function ErrorBox({ children }: { children: ReactNode }) {
  if (!children) return null;
  return <Callout role="alert" icon={AlertCircle} className="border-red-200 bg-red-50 text-danger">{children}</Callout>;
}

export function Notice({ children }: { children: ReactNode }) {
  return <Callout icon={AlertTriangle} className="border-amber-200 bg-amber-50 text-amber-900">{children}</Callout>;
}

export function InfoBox({ children }: { children: ReactNode }) {
  return <Callout icon={Info} className="border-accent/15 bg-accent-soft text-accent">{children}</Callout>;
}

export function SuccessBox({ children }: { children: ReactNode }) {
  return <Callout role="status" icon={CheckCircle2} className="border-emerald-200 bg-emerald-50 text-teal">{children}</Callout>;
}

export function Spinner({ className = "size-4" }: { className?: string }) {
  return <Loader2 aria-hidden className={`animate-spin ${className}`} />;
}

export function Loading({ label = "Memuat…" }: { label?: string }) {
  return (
    <p className="flex items-center justify-center gap-2 py-10 text-sm text-muted">
      <Spinner /> {label}
    </p>
  );
}

export function Empty({ children, icon: Icon, action }: { children: ReactNode; icon?: LucideIcon; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-border-strong bg-surface/60 px-6 py-10 text-center text-sm text-muted">
      {Icon && <span className="grid size-10 place-items-center rounded-full bg-subtle text-muted"><Icon aria-hidden className="size-5" /></span>}
      <div className="max-w-md">{children}</div>
      {action}
    </div>
  );
}

export function Progress({ value, label, tone = "accent" }: { value: number; label?: string; tone?: "accent" | "teal" | "warning" }) {
  const v = Math.max(0, Math.min(100, Math.round(value)));
  const bar = tone === "teal" ? "bg-teal" : tone === "warning" ? "bg-warning" : "bg-accent";
  return (
    <div role="progressbar" aria-valuenow={v} aria-valuemin={0} aria-valuemax={100} aria-label={label} className="h-1.5 w-full overflow-hidden rounded-full bg-subtle">
      <div className={`h-full rounded-full ${bar} transition-[width]`} style={{ width: `${v}%` }} />
    </div>
  );
}

/** Tombol pintasan keyboard, mis. <Kbd>Ctrl</Kbd>+<Kbd>S</Kbd> (untuk pengguna yang terbiasa keyboard). */
export function Kbd({ children }: { children: ReactNode }) {
  return <kbd className="rounded border border-border-strong bg-surface px-1.5 py-px font-sans text-[11px] font-medium text-muted shadow-card">{children}</kbd>;
}

export function Field({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <label className="block space-y-1.5">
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
  "min-h-9 rounded-xl border border-border bg-surface px-3 py-1.5 text-sm shadow-card outline-none transition-colors placeholder:text-muted/70 hover:border-border-strong focus:border-accent focus:ring-3 focus:ring-accent/15 disabled:bg-subtle disabled:text-muted";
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
      className={`m-auto w-[calc(100%-2rem)] ${full ? "max-w-6xl" : wide ? "max-w-3xl" : "max-w-lg"} rounded-2xl border border-border bg-surface p-0 text-foreground shadow-pop backdrop:bg-[#1b2433]/40 backdrop:backdrop-blur-[2px]`}
    >
      {open && (
        <div className="animate-pop">
          <header className="flex items-center justify-between gap-3 border-b border-border px-5 py-3.5">
            <h2 id={titleId} className="text-base font-semibold">{title}</h2>
            <button type="button" onClick={onClose} className="grid size-8 place-items-center rounded-md text-muted hover:bg-subtle hover:text-foreground" aria-label="Tutup">
              <X aria-hidden className="size-4" />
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
    <div role="tablist" className="flex gap-1 overflow-x-auto border-b border-border">
      {tabs.map((t) => (
        <button
          key={t.id}
          role="tab"
          type="button"
          aria-selected={value === t.id}
          onClick={() => onChange(t.id)}
          className={`-mb-px whitespace-nowrap border-b-2 px-3 py-2.5 text-sm transition-colors ${value === t.id ? "border-accent font-semibold text-accent" : "border-transparent text-muted hover:text-foreground"}`}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}
