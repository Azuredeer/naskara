"use client";

// Kolom persamaan visual (MathLive): pengguna mengetik angka dan huruf langsung ke dalam kotak isian
// (pembilang, penyebut, pangkat, ...) dan langsung melihat bentuk rumusnya. Nilai yang dikirim keluar tetap LaTeX.
import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";
import { normalizeMathLive } from "@/lib/editor/mathlive";

type MathfieldLike = HTMLElement & {
  value: string;
  getValue(format: string): string;
  setValue(value: string, options?: Record<string, unknown>): void;
  executeCommand(cmd: unknown): boolean;
  focus(): void;
  smartFence: boolean;
  mathVirtualKeyboardPolicy: string;
};

export type MathFieldHandle = { insert: (latex: string) => void; focus: () => void };

let loaded: Promise<void> | null = null;
function loadMathLive(): Promise<void> {
  loaded ??= import("mathlive").then(({ MathfieldElement }) => {
    MathfieldElement.fontsDirectory = "/mathlive/fonts";
    MathfieldElement.soundsDirectory = null;
  });
  return loaded;
}

export const MathField = forwardRef<MathFieldHandle, {
  value: string;
  onChange: (latex: string) => void;
  onSubmit?: () => void;
  onCancel?: () => void;
  invalid?: boolean;
  /** fokus otomatis saat siap (editor: ya; demo di halaman Panduan: tidak, agar halaman tidak melompat) */
  autoFocus?: boolean;
}>(function MathField({ value, onChange, onSubmit, onCancel, invalid, autoFocus = true }, ref) {
  const host = useRef<HTMLDivElement>(null);
  const field = useRef<MathfieldLike | null>(null);
  const [ready, setReady] = useState(false);
  const handlers = useRef({ onChange, onSubmit, onCancel });
  handlers.current = { onChange, onSubmit, onCancel };

  useImperativeHandle(ref, () => ({
    insert: (latex) => {
      const mf = field.current;
      if (!mf) return;
      mf.executeCommand(["insert", latex, { focus: true, selectionMode: "placeholder", format: "latex" }]);
      handlers.current.onChange(normalizeMathLive(mf.getValue("latex")));
    },
    focus: () => field.current?.focus(),
  }));

  useEffect(() => {
    let cancelled = false;
    loadMathLive().then(() => {
      if (cancelled || !host.current) return;
      const mf = document.createElement("math-field") as MathfieldLike;
      mf.setAttribute("aria-label", "Persamaan");
      mf.smartFence = true;
      mf.mathVirtualKeyboardPolicy = "auto";
      mf.className = "math-input";
      mf.value = value;
      mf.addEventListener("input", () => handlers.current.onChange(normalizeMathLive(mf.getValue("latex"))));
      mf.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); handlers.current.onSubmit?.(); }
        if (e.key === "Escape") handlers.current.onCancel?.();
        e.stopPropagation(); // jangan sampai tombol diteruskan ke editor dokumen
      });
      host.current.replaceChildren(mf);
      field.current = mf;
      setReady(true);
      if (autoFocus) requestAnimationFrame(() => mf.focus());
    });
    return () => { cancelled = true; field.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- elemen dibuat sekali; nilai disinkronkan di efek berikut
  }, []);

  // Sinkronkan bila nilai diubah dari luar (mis. dari mode LaTeX).
  useEffect(() => {
    const mf = field.current;
    if (mf && normalizeMathLive(mf.getValue("latex")) !== value) mf.setValue(value, { silenceNotifications: true });
  }, [value]);

  return (
    <div className={`rounded-lg border bg-surface px-2 py-1 transition-colors focus-within:border-accent ${invalid ? "border-danger" : "border-border-strong"}`}>
      <div ref={host} className="min-h-12 text-xl" />
      {!ready && <p className="py-2 text-xs text-muted">Memuat kolom persamaan…</p>}
    </div>
  );
});
