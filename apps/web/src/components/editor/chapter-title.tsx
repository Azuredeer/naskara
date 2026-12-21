"use client";

// Judul bab di atas editor: tampil sebagai judul, dengan tombol pensil untuk menggantinya. Judul dari template
// menjadi judul bawaan; mahasiswa dapat mengembalikannya kapan saja.
import { Check, Pencil, RotateCcw, X } from "lucide-react";
import { useState } from "react";

export function ChapterTitle({ value, templateTitle, onChange }: {
  value: string;
  templateTitle: string;
  onChange: (title: string | null) => void;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const custom = value !== templateTitle;

  if (draft !== null) {
    const save = () => {
      const t = draft.trim();
      onChange(t && t !== templateTitle ? t : null);
      setDraft(null);
    };
    return (
      <form className="mt-1 flex items-center justify-center gap-1.5" onSubmit={(e) => { e.preventDefault(); save(); }}>
        <input
          autoFocus
          aria-label="Judul bab"
          maxLength={200}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Escape") setDraft(null); }}
          placeholder={templateTitle || "Judul bab"}
          className="w-full max-w-xl rounded-lg border border-accent bg-surface px-3 py-1.5 text-center font-display text-[1.4rem] font-semibold uppercase outline-none"
        />
        <button type="submit" aria-label="Simpan judul" title="Simpan (Enter)"
          className="grid size-9 shrink-0 place-items-center rounded-lg bg-accent text-white hover:bg-accent-hover">
          <Check aria-hidden className="size-4" />
        </button>
        <button type="button" onClick={() => setDraft(null)} aria-label="Batal" title="Batal (Esc)"
          className="grid size-9 shrink-0 place-items-center rounded-lg text-muted hover:bg-subtle hover:text-foreground">
          <X aria-hidden className="size-4" />
        </button>
      </form>
    );
  }

  return (
    <div className="group mt-1">
      <div className="flex items-center justify-center gap-1">
        <h1 className="font-display text-[1.6rem] font-semibold uppercase leading-snug tracking-wide">{value || templateTitle || "Judul bab"}</h1>
        <button type="button" onClick={() => setDraft(value)} aria-label="Ubah judul bab" title="Ubah judul bab"
          className="grid size-8 shrink-0 place-items-center rounded-md text-muted hover:bg-subtle hover:text-accent">
          <Pencil aria-hidden className="size-4" />
        </button>
      </div>
      {custom && templateTitle && (
        <button type="button" onClick={() => onChange(null)}
          className="mt-0.5 inline-flex items-center gap-1 text-xs text-muted hover:text-accent">
          <RotateCcw aria-hidden className="size-3" /> Kembalikan judul template ({templateTitle})
        </button>
      )}
    </div>
  );
}
