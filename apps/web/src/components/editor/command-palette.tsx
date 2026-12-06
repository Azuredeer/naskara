"use client";

// Ctrl+K: cari & lompat ke bagian dokumen atau jalankan perintah (Data dokumen, Pratinjau, PDF, ...).
// Untuk pengguna keyboard; pengguna lain tetap bisa memakai tombol biasa.
import { CornerDownLeft, Search } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Kbd } from "../ui";

export type Command = { id: string; label: string; group: "Bagian" | "Perintah"; hint?: string; run: () => void };

export function CommandPalette({ open, onClose, commands }: { open: boolean; onClose: () => void; commands: Command[] }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [q, setQ] = useState("");
  const [idx, setIdx] = useState(0);

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);

  const shown = useMemo(() => {
    const n = q.trim().toLowerCase();
    return commands.filter((c) => !n || c.label.toLowerCase().includes(n) || (c.hint ?? "").toLowerCase().includes(n)).slice(0, 30);
  }, [commands, q]);

  function choose(c: Command | undefined) {
    if (!c) return;
    onClose();
    c.run();
  }

  return (
    <dialog
      ref={ref}
      aria-label="Cari bagian atau perintah"
      onClose={() => { setQ(""); setIdx(0); onClose(); }}
      className="mx-auto mt-[12vh] w-[calc(100%-2rem)] max-w-xl rounded-xl border border-border bg-surface p-0 text-foreground shadow-pop backdrop:bg-[#1b2433]/40"
    >
      {open && (
        <div className="animate-in">
          <div className="flex items-center gap-2 border-b border-border px-4">
            <Search aria-hidden className="size-4 text-muted" />
            <input
              autoFocus
              aria-label="Cari bagian atau perintah"
              placeholder="Ketik nama bab, bagian, atau perintah…"
              className="h-12 flex-1 bg-transparent text-sm outline-none"
              value={q}
              onChange={(e) => { setQ(e.target.value); setIdx(0); }}
              onKeyDown={(e) => {
                if (e.key === "ArrowDown") { e.preventDefault(); setIdx((i) => Math.min(i + 1, shown.length - 1)); }
                if (e.key === "ArrowUp") { e.preventDefault(); setIdx((i) => Math.max(i - 1, 0)); }
                if (e.key === "Enter") { e.preventDefault(); choose(shown[idx]); }
              }}
            />
            <Kbd>Esc</Kbd>
          </div>
          <ul role="listbox" aria-label="Hasil" className="max-h-80 overflow-y-auto p-1.5">
            {shown.length === 0 && <li className="px-3 py-6 text-center text-sm text-muted">Tidak ada yang cocok.</li>}
            {shown.map((c, i) => (
              <li key={c.id} role="option" aria-selected={i === idx}>
                <button
                  type="button"
                  onMouseEnter={() => setIdx(i)}
                  onClick={() => choose(c)}
                  className={`flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm ${i === idx ? "bg-accent-soft text-accent" : ""}`}
                >
                  <span className="w-16 shrink-0 text-[11px] uppercase tracking-wide text-muted">{c.group}</span>
                  <span className="min-w-0 flex-1 truncate">{c.label}</span>
                  {c.hint && <span className="shrink-0 text-xs text-muted">{c.hint}</span>}
                  {i === idx && <CornerDownLeft aria-hidden className="size-3.5 shrink-0" />}
                </button>
              </li>
            ))}
          </ul>
          <p className="flex items-center gap-3 border-t border-border px-4 py-2 text-xs text-muted">
            <span><Kbd>↑</Kbd> <Kbd>↓</Kbd> pilih</span><span><Kbd>Enter</Kbd> buka</span><span><Kbd>Ctrl</Kbd>+<Kbd>S</Kbd> simpan sekarang</span>
          </p>
        </div>
      )}
    </dialog>
  );
}
