"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { formatReferenceLine, type Reference } from "@/lib/editor/citation-format";
import { errorMessage } from "@/lib/use-api";
import { Badge, Button, ErrorBox, Field, inputClass } from "../ui";

type Item = {
  key: string;
  line: number;
  bibtex_type: string;
  status: "ok" | "duplicate" | "invalid";
  reference: Omit<Reference, "id"> | null;
  errors: string[];
  warnings: string[];
};
type Preview = { items: Item[]; ok: number; duplicates: number; invalid: number };

const MAX_BYTES = 2_000_000;

/** Impor dari Mendeley/Zotero/JabRef/Google Scholar: unggah .bib atau tempel teks → pratinjau → impor yang dipilih. */
export function BibtexImport({ onDone }: { onDone: (created: number) => void }) {
  const [text, setText] = useState("");
  const [preview, setPreview] = useState<Preview>();
  const [chosen, setChosen] = useState<Set<number>>(new Set());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [result, setResult] = useState<{ created: number; skipped: string[] }>();

  async function loadFile(file: File) {
    setError(undefined);
    if (file.size > MAX_BYTES) return setError("Berkas terlalu besar (maksimal 2 MB). Pecah menjadi beberapa berkas.");
    setText(await file.text());
  }

  async function check() {
    setBusy(true);
    setError(undefined);
    try {
      const p = await api<Preview>("/references/import/preview", { method: "POST", body: JSON.stringify({ bibtex: text }) });
      setPreview(p);
      setChosen(new Set(p.items.flatMap((it, i) => (it.status === "ok" ? [i] : []))));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function doImport() {
    if (!preview) return;
    setBusy(true);
    setError(undefined);
    try {
      const references = [...chosen].sort((a, b) => a - b).map((i) => preview.items[i].reference);
      const r = await api<{ created: Reference[]; skipped: string[] }>("/references/import", {
        method: "POST",
        body: JSON.stringify({ references }),
      });
      setResult({ created: r.created.length, skipped: r.skipped });
      onDone(r.created.length);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  if (result) {
    return (
      <div className="space-y-3 text-sm">
        <p role="status" className="rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-emerald-900">
          {result.created} referensi berhasil diimpor ke pustaka.
          {result.skipped.length > 0 && ` ${result.skipped.length} dilewati karena sudah ada.`}
        </p>
        <Button onClick={() => { setResult(undefined); setPreview(undefined); setText(""); }}>Impor berkas lain</Button>
      </div>
    );
  }

  if (!preview) {
    return (
      <div className="space-y-3 text-sm">
        <p className="text-muted">
          Ekspor pustaka dari Mendeley, Zotero, JabRef, atau Google Scholar dalam format <b>BibTeX (.bib)</b>, lalu unggah atau tempel isinya.
          Anda dapat memeriksa hasilnya sebelum menyimpan.
        </p>
        <Field label="Berkas .bib">
          <input type="file" accept=".bib,.bibtex,.txt,text/plain,application/x-bibtex" className="text-sm"
            onChange={(e) => e.target.files?.[0] && loadFile(e.target.files[0])} />
        </Field>
        <Field label="atau tempel teks BibTeX">
          <textarea aria-label="Teks BibTeX" rows={8} className={`${inputClass} font-mono text-xs`} value={text}
            placeholder={"@article{kunci,\n  author = {Keluarga, Nama},\n  title = {Judul},\n  ...\n}"}
            onChange={(e) => setText(e.target.value)} />
        </Field>
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end">
          <Button variant="primary" disabled={busy || !text.trim()} onClick={check}>{busy ? "Memeriksa…" : "Periksa"}</Button>
        </div>
      </div>
    );
  }

  const toggle = (i: number) => setChosen((s) => { const n = new Set(s); if (n.has(i)) n.delete(i); else n.add(i); return n; });
  return (
    <div className="space-y-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="green">{preview.ok} siap diimpor</Badge>
        {preview.duplicates > 0 && <Badge tone="gray">{preview.duplicates} sudah ada</Badge>}
        {preview.invalid > 0 && <Badge tone="red">{preview.invalid} tidak dapat diimpor</Badge>}
        <span className="flex-1" />
        <button type="button" className="text-xs text-accent underline" onClick={() => setPreview(undefined)}>Ganti berkas</button>
      </div>
      <ul aria-label="Hasil pemeriksaan BibTeX" className="max-h-96 divide-y divide-border overflow-y-auto rounded-md border border-border">
        {preview.items.map((it, i) => (
          <li key={`${it.key}-${i}`} className={`flex gap-2 px-3 py-2 ${it.status === "invalid" ? "bg-danger/5" : ""}`}>
            <input type="checkbox" className="mt-1" aria-label={`Impor ${it.key}`} disabled={it.status !== "ok"}
              checked={chosen.has(i)} onChange={() => toggle(i)} />
            <div className="min-w-0 flex-1">
              {it.reference && it.status !== "invalid" ? (
                <p>{formatReferenceLine({ ...it.reference, id: it.key } as Reference)}</p>
              ) : (
                <p className="font-mono text-xs">@{it.bibtex_type}{"{"}{it.key}{"}"} · baris {it.line}</p>
              )}
              {it.status === "duplicate" && <p className="text-xs text-muted">Sudah ada di pustaka atau ganda di berkas ini; dilewati.</p>}
              {it.errors.map((e) => <p key={e} className="text-xs text-danger">{e}</p>)}
              {it.warnings.map((w) => <p key={w} className="text-xs text-amber-800">{w}</p>)}
            </div>
          </li>
        ))}
      </ul>
      <ErrorBox>{error}</ErrorBox>
      <div className="flex justify-end">
        <Button variant="primary" disabled={busy || chosen.size === 0} onClick={doImport}>
          {busy ? "Mengimpor…" : `Impor ${chosen.size} referensi`}
        </Button>
      </div>
    </div>
  );
}
