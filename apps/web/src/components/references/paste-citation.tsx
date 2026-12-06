"use client";

// Satu kotak untuk menempel kutipan dari Google Scholar (BibTeX/APA/MLA/Chicago/Harvard/Vancouver) atau DOI.
// BibTeX diurai server; DOI dilengkapi dari Crossref; format teks lain ditebak (lib/references/paste-citation) lalu
// ditampilkan di form untuk diperiksa. Hanya DOI yang dikirim ke layanan luar (lewat server).
import { useState } from "react";
import { api } from "@/lib/api";
import type { Reference } from "@/lib/editor/citation-format";
import { extractDoi, guessCitation, isBibtex } from "@/lib/references/paste-citation";
import { errorMessage } from "@/lib/use-api";
import { Button } from "../ui";

type Lookup = { reference: Partial<Reference>; errors: string[]; duplicate_of: string | null };
type PreviewItem = { status: "ok" | "duplicate" | "invalid"; reference: Omit<Reference, "id"> | null; errors: string[] };
type Note = { tone: "ok" | "warn" | "error"; text: string };

const TONE = { ok: "text-emerald-700", warn: "text-amber-800", error: "text-danger" };

export function PasteCitation({ onFound, onManyImported }: { onFound: (ref: Partial<Reference>) => void; onManyImported?: (refs: Reference[]) => void }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<Note>();
  const t = text.trim();
  const doi = extractDoi(t);
  const onlyDoi = !!doi && t.replace(/^(https?:\/\/(dx\.)?doi\.org\/|doi:\s*)/i, "").replace(/[.\s]+$/, "") === doi;

  async function fromBibtex() {
    const p = await api<{ items: PreviewItem[] }>("/references/import/preview", { method: "POST", body: JSON.stringify({ bibtex: t }) });
    const ok = p.items.filter((i) => i.status === "ok" && i.reference);
    if (p.items.length === 1) {
      const it = p.items[0];
      if (!it.reference) return setNote({ tone: "error", text: `BibTeX tidak bisa dibaca: ${it.errors[0] ?? "format tidak dikenal"}.` });
      onFound(it.reference);
      return setNote(it.status === "duplicate"
        ? { tone: "warn", text: "Referensi ini sudah ada di pustaka Anda." }
        : { tone: "ok", text: "Data terisi dari BibTeX. Periksa sebentar, lalu simpan." });
    }
    if (!ok.length) return setNote({ tone: "error", text: "Tidak ada entri BibTeX yang bisa diimpor (semua sudah ada atau tidak lengkap)." });
    const r = await api<{ created: Reference[]; skipped: string[] }>("/references/import", { method: "POST", body: JSON.stringify({ references: ok.map((i) => i.reference) }) });
    setText("");
    setNote({ tone: "ok", text: `${r.created.length} referensi dari BibTeX masuk ke pustaka.${p.items.length - ok.length ? ` ${p.items.length - ok.length} dilewati (sudah ada/tidak lengkap).` : ""}` });
    onManyImported?.(r.created);
  }

  function fromText(prefix = "") {
    const g = guessCitation(t);
    onFound(g.reference);
    const style = g.style === "tidak dikenal" ? "Format tidak dikenali; hanya sebagian yang terisi." : `Ditebak dari format ${g.style}.`;
    setNote({ tone: "warn", text: `${prefix}${style} Periksa penulis, judul, dan nama jurnal sebelum menyimpan${g.missing.length ? ` — belum terisi: ${g.missing.join(", ")}` : ""}. Untuk hasil paling akurat, salin versi BibTeX.` });
  }

  async function fill() {
    setBusy(true);
    setNote(undefined);
    try {
      if (isBibtex(t)) return await fromBibtex();
      if (doi) {
        try {
          const r = await api<Lookup>(`/references/lookup?doi=${encodeURIComponent(doi)}`);
          onFound(r.reference);
          if (r.duplicate_of) return setNote({ tone: "warn", text: "Referensi dengan DOI ini sudah ada di pustaka Anda." });
          return setNote(r.errors.length
            ? { tone: "warn", text: `Data dari Crossref belum lengkap; lengkapi sebelum menyimpan (${r.errors[0]}).` }
            : { tone: "ok", text: "Data terisi dari Crossref lewat DOI. Periksa sebentar, lalu simpan." });
        } catch (e) {
          if (onlyDoi) return setNote({ tone: "error", text: errorMessage(e) });
          return fromText(`DOI tidak bisa dicari (${errorMessage(e)}). `);
        }
      }
      fromText();
    } catch (e) {
      setNote({ tone: "error", text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  }

  const crossrefSearch = `https://search.crossref.org/search/works?q=${encodeURIComponent(t.slice(0, 300))}&from_ui=yes`;
  return (
    <div className="space-y-2 rounded-md border border-accent/30 bg-accent/5 p-3">
      <label className="block text-sm font-medium" htmlFor="paste-citation">Tempel kutipan dari Google Scholar, atau DOI</label>
      <textarea
        id="paste-citation"
        aria-label="Kutipan yang ditempel"
        rows={3}
        className="w-full rounded-md border border-border bg-surface px-3 py-2 font-mono text-xs"
        placeholder={'@article{...}  atau  Kim, J. (2002). Judul. Jurnal, 12(3), 45-67.  atau  10.xxxx/...'}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <div className="flex flex-wrap items-center gap-2">
        <Button variant="primary" size="sm" disabled={busy || !t} onClick={fill}>{busy ? "Membaca…" : "Isi otomatis"}</Button>
        {t && !doi && !isBibtex(t) && (
          <a href={crossrefSearch} target="_blank" rel="noopener noreferrer" className="text-xs text-accent underline">Cari DOI-nya di Crossref ↗</a>
        )}
        {t && <span className="text-xs text-muted">Terdeteksi: {isBibtex(t) ? "BibTeX" : onlyDoi ? "DOI" : doi ? "kutipan ber-DOI" : "kutipan teks"}</span>}
      </div>
      {note && <p role="status" className={`text-xs ${TONE[note.tone]}`}>{note.text}</p>}
      <details className="text-xs text-muted">
        <summary className="cursor-pointer text-accent">Cara salin dari Google Scholar</summary>
        <ol className="mt-1 list-decimal space-y-0.5 pl-5">
          <li>Cari artikel di <span className="font-medium">scholar.google.com</span>.</li>
          <li>Klik <span className="font-medium">❞ Kutip</span> di bawah judul artikel.</li>
          <li>Klik <span className="font-medium">BibTeX</span> (paling akurat) → salin semua teksnya. Atau salin baris APA/MLA langsung dari jendela itu.</li>
          <li>Tempel di kotak ini → <span className="font-medium">Isi otomatis</span> → periksa → simpan.</li>
        </ol>
        <p className="mt-1">Beberapa BibTeX sekaligus langsung masuk ke pustaka. DOI (diawali <code>10.</code>) ada di halaman pertama PDF artikel atau di situs jurnal. Skripsi, buku lokal, dan situs web sering tidak punya DOI: isi form secara manual.</p>
      </details>
    </div>
  );
}
