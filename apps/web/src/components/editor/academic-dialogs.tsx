"use client";

import { use, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { formatCitation, formatReferenceLine, type Reference } from "@/lib/editor/citation-format";
import { errorMessage } from "@/lib/use-api";
import { Button, Dialog, Empty, ErrorBox, Field, inputClass, Tabs } from "../ui";
import { AcademicContext, useAcademic } from "./academic-context";

export type CitationAttrs = { reference_ids: string[]; mode?: "parenthetical" | "narrative"; locator?: string | null };

const TYPES: Record<string, string> = {
  article: "Artikel jurnal",
  book: "Buku",
  inproceedings: "Prosiding",
  thesis: "Skripsi/tesis/disertasi",
  online: "Sumber daring",
  report: "Laporan",
};

export function CitationDialog({
  open,
  initial,
  onClose,
  onSubmit,
}: {
  open: boolean;
  initial?: CitationAttrs;
  onClose: () => void;
  onSubmit: (attrs: CitationAttrs) => void;
}) {
  const { references, style } = useAcademic();
  const [tab, setTab] = useState<"pick" | "new">(references.length ? "pick" : "new");
  const [selected, setSelected] = useState<string[]>(initial?.reference_ids ?? []);
  const [mode, setMode] = useState<"parenthetical" | "narrative">(initial?.mode ?? "parenthetical");
  const [locator, setLocator] = useState(initial?.locator ?? "");
  const [q, setQ] = useState("");
  const shown = useMemo(() => {
    const n = q.trim().toLowerCase();
    return references.filter((r) => !n || formatReferenceLine(r).toLowerCase().includes(n));
  }, [references, q]);
  const preview = formatCitation(selected.map((id) => references.find((r) => r.id === id)), mode, locator || null, style);

  return (
    <Dialog open={open} onClose={onClose} title={initial ? "Ubah sitasi" : "Sisipkan sitasi"} wide>
      <div className="space-y-4">
        <Tabs<"pick" | "new"> value={tab} onChange={setTab} tabs={[{ id: "pick", label: `Pustaka saya (${references.length})` }, { id: "new", label: "Tambah referensi" }]} />
        {tab === "pick" ? (
          <>
            <input className={inputClass} placeholder="Cari penulis, judul, tahun…" value={q} onChange={(e) => setQ(e.target.value)} />
            {!shown.length ? (
              <Empty>{references.length ? "Tidak ada yang cocok." : "Pustaka masih kosong. Tambahkan referensi dulu."}</Empty>
            ) : (
              <ul className="max-h-64 space-y-1 overflow-y-auto">
                {shown.map((r) => (
                  <li key={r.id}>
                    <label className={`flex cursor-pointer gap-2 rounded px-2 py-1.5 text-sm ${selected.includes(r.id) ? "bg-accent/10" : "hover:bg-background"}`}>
                      <input
                        type="checkbox"
                        checked={selected.includes(r.id)}
                        onChange={(e) => setSelected(e.target.checked ? [...selected, r.id] : selected.filter((x) => x !== r.id))}
                      />
                      <span>{formatReferenceLine(r)}</span>
                    </label>
                  </li>
                ))}
              </ul>
            )}
            <div className="grid grid-cols-2 gap-3">
              <Field label="Bentuk sitasi">
                <select className={inputClass} value={mode} onChange={(e) => setMode(e.target.value as typeof mode)}>
                  <option value="parenthetical">Dalam kurung — (Kim, 2002)</option>
                  <option value="narrative">Naratif — Kim (2002)</option>
                </select>
              </Field>
              <Field label="Halaman/lokasi" hint="opsional">
                <input className={inputClass} maxLength={40} placeholder={`mis. ${style.locatorPrefix} 12`} value={locator} onChange={(e) => setLocator(e.target.value)} />
              </Field>
            </div>
            <p className="rounded bg-background px-3 py-2 text-sm">Pratinjau: <b>{selected.length ? preview : "—"}</b></p>
            <div className="flex justify-end gap-2">
              <Button onClick={onClose}>Batal</Button>
              <Button variant="primary" disabled={!selected.length} onClick={() => onSubmit({ reference_ids: selected, mode, locator: locator.trim() || null })}>
                {initial ? "Simpan" : "Sisipkan"}
              </Button>
            </div>
          </>
        ) : (
          <ReferenceForm
            onSaved={(r) => {
              setSelected((s) => [...s, r.id]);
              setTab("pick");
            }}
          />
        )}
      </div>
    </Dialog>
  );
}

/** Form referensi baru/ubah. Penulis ditulis satu per baris: "Keluarga, Nama" atau nama organisasi. */
export function ReferenceForm({ initial, onSaved }: { initial?: Reference; onSaved: (r: Reference) => void }) {
  const reloadReferences = use(AcademicContext)?.reloadReferences ?? (() => undefined);
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [type, setType] = useState(initial?.type ?? "article");
  // Isian dari pencarian DOI: form di-mount ulang (formKey) agar defaultValue terisi data baru.
  const [prefill, setPrefill] = useState<Partial<Reference>>();
  const [formKey, setFormKey] = useState(0);
  const src: Partial<Reference> | undefined = prefill ?? initial;
  const authorText = (src?.authors ?? []).map((a) => a.organization ?? [a.family, a.given].filter(Boolean).join(", ")).join("\n");

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    e.stopPropagation();
    const f = new FormData(e.currentTarget);
    const val = (k: string) => String(f.get(k) ?? "").trim() || null;
    const authors = String(f.get("authors") ?? "")
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean)
      .map((l) => (l.includes(",") ? { family: l.split(",")[0].trim(), given: l.split(",").slice(1).join(",").trim() || undefined } : { organization: l }));
    setBusy(true);
    setError(undefined);
    try {
      const body = {
        type, title: val("title"), authors, year: Number(f.get("year")), container_title: val("container_title"), publisher: val("publisher"),
        volume: val("volume"), issue: val("issue"), pages: val("pages"), doi: val("doi"), url: val("url"), accessed_on: val("accessed_on"),
      };
      const r = await api<Reference>(initial ? `/references/${initial.id}` : "/references", { method: initial ? "PUT" : "POST", body: JSON.stringify(body) });
      reloadReferences();
      onSaved(r);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const container = type === "inproceedings" ? "Nama prosiding" : type === "article" ? "Nama jurnal" : "Judul buku/terbitan induk";
  const publisher = type === "thesis" || type === "report" ? "Institusi" : "Penerbit";
  return (
    <div className="space-y-3">
      {!initial && (
        <DoiLookup
          onFound={(ref) => {
            setPrefill(ref);
            setType(ref.type ?? "article");
            setFormKey((k) => k + 1);
          }}
        />
      )}
      <form key={formKey} onSubmit={submit} className="space-y-3">
      <div className="grid grid-cols-3 gap-3">
        <Field label="Jenis">
          <select className={inputClass} value={type} onChange={(e) => setType(e.target.value)}>
            {Object.entries(TYPES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </Field>
        <Field label="Tahun"><input name="year" type="number" required min={1000} max={2200} defaultValue={src?.year} className={inputClass} /></Field>
        <Field label="DOI" hint="opsional"><input name="doi" defaultValue={src?.doi ?? ""} placeholder="10.xxxx/..." className={inputClass} /></Field>
      </div>
      <Field label="Judul"><input name="title" required defaultValue={src?.title} className={inputClass} /></Field>
      <Field label="Penulis" hint="satu per baris: Keluarga, Nama — atau nama organisasi">
        <textarea name="authors" required rows={3} defaultValue={authorText} placeholder={"Kim, Jae\nLee, S."} className={inputClass} />
      </Field>
      {type !== "book" && type !== "online" && (
        <Field label={container}><input name="container_title" defaultValue={src?.container_title ?? ""} className={inputClass} /></Field>
      )}
      <div className="grid grid-cols-4 gap-3">
        {type === "article" && <Field label="Volume"><input name="volume" defaultValue={src?.volume ?? ""} className={inputClass} /></Field>}
        {type === "article" && <Field label="Nomor"><input name="issue" defaultValue={src?.issue ?? ""} className={inputClass} /></Field>}
        <Field label="Halaman" hint="mis. 10-20"><input name="pages" defaultValue={src?.pages ?? ""} className={inputClass} /></Field>
        {type !== "article" && <Field label={publisher}><input name="publisher" defaultValue={src?.publisher ?? ""} className={inputClass} /></Field>}
      </div>
      {type === "online" && (
        <div className="grid grid-cols-2 gap-3">
          <Field label="URL"><input name="url" type="url" defaultValue={src?.url ?? ""} className={inputClass} /></Field>
          <Field label="Tanggal diakses"><input name="accessed_on" type="date" defaultValue={src?.accessed_on ?? ""} className={inputClass} /></Field>
        </div>
      )}
      <ErrorBox>{error}</ErrorBox>
      <div className="flex justify-end">
        <Button type="submit" variant="primary" disabled={busy}>{initial ? "Simpan perubahan" : "Simpan & pilih"}</Button>
      </div>
      </form>
    </div>
  );
}

type Lookup = { reference: Partial<Reference>; errors: string[]; duplicate_of: string | null };

/** Isi form dari DOI (Crossref). Hanya DOI yang dikirim ke layanan luar. */
function DoiLookup({ onFound }: { onFound: (ref: Partial<Reference>) => void }) {
  const [doi, setDoi] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ tone: "ok" | "warn" | "error"; text: string }>();

  async function search() {
    setBusy(true);
    setNote(undefined);
    try {
      const r = await api<Lookup>(`/references/lookup?doi=${encodeURIComponent(doi.trim())}`);
      onFound(r.reference);
      if (r.duplicate_of) setNote({ tone: "warn", text: "Referensi dengan DOI ini sudah ada di pustaka Anda." });
      else if (r.errors.length) setNote({ tone: "warn", text: `Data dari Crossref belum lengkap; lengkapi sebelum menyimpan (${r.errors[0]}).` });
      else setNote({ tone: "ok", text: "Data terisi dari Crossref. Periksa kembali sebelum menyimpan." });
    } catch (e) {
      setNote({ tone: "error", text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  }

  const tone = { ok: "text-emerald-700", warn: "text-amber-800", error: "text-danger" };
  // Yang diketik bukan DOI (mis. judul artikel)? Tawarkan pencarian judul di Crossref (dibuka di tab baru).
  const looksLikeDoi = /^(https?:\/\/(dx\.)?doi\.org\/|doi:\s*)?10\.\d{4,9}\//i.test(doi.trim());
  const crossrefSearch = `https://search.crossref.org/search/works?q=${encodeURIComponent(doi.trim())}&from_ui=yes`;
  return (
    <div className="rounded-md border border-border bg-background p-3">
      <div className="flex items-end gap-2">
        <div className="flex-1">
          <Field label="Isi otomatis dari DOI" hint="opsional">
            <input
              aria-label="DOI untuk dicari"
              className={inputClass}
              placeholder="10.xxxx/... atau https://doi.org/..."
              value={doi}
              onChange={(e) => setDoi(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  if (doi.trim()) void search();
                }
              }}
            />
          </Field>
        </div>
        {doi.trim() && !looksLikeDoi ? (
          <a href={crossrefSearch} target="_blank" rel="noopener noreferrer"
            className="rounded-md border border-border bg-surface px-3.5 py-1.5 text-sm hover:bg-background">
            Cari judul di Crossref ↗
          </a>
        ) : (
          <Button disabled={busy || !doi.trim()} onClick={search}>{busy ? "Mencari…" : "Cari"}</Button>
        )}
      </div>
      {doi.trim() && !looksLikeDoi && (
        <p className="mt-2 text-xs text-muted">Ini tampaknya judul, bukan DOI. Cari judulnya di Crossref, salin DOI dari hasil pencarian, lalu tempel di sini.</p>
      )}
      {note && <p role="status" className={`mt-2 text-xs ${tone[note.tone]}`}>{note.text}</p>}
      <details className="mt-2 text-xs text-muted">
        <summary className="cursor-pointer text-accent">Di mana menemukan DOI?</summary>
        <p className="mt-1">DOI adalah kode unik artikel/buku yang selalu diawali <code>10.</code>, mis. <code>10.1016/j.jhydrol.2020.124567</code>.</p>
        <ul className="mt-1 list-disc pl-5">
          <li>Halaman pertama PDF artikel: tertulis <code>DOI: 10.…</code> atau <code>https://doi.org/10.…</code>.</li>
          <li>Halaman artikel di situs jurnal: dekat judul atau tombol “Cite”.</li>
          <li>Tidak tahu DOI-nya? Ketik judul artikel di kotak di atas, lalu pilih “Cari judul di Crossref”.</li>
          <li>Skripsi, buku lokal, dan situs web sering tidak punya DOI. Isi form di bawah secara manual.</li>
        </ul>
      </details>
    </div>
  );
}

export type Target = { id: string; kind: string; label: string; text: string };

export function CrossRefDialog({ open, targets, onClose, onSubmit }: { open: boolean; targets: Target[]; onClose: () => void; onSubmit: (id: string) => void }) {
  const [kind, setKind] = useState("table");
  const kinds = [
    { id: "table", label: "Tabel" },
    { id: "figure", label: "Gambar" },
    { id: "equation", label: "Persamaan" },
    { id: "heading", label: "Subbab" },
  ];
  const list = targets.filter((t) => t.kind === kind);
  return (
    <Dialog open={open} onClose={onClose} title="Sisipkan referensi silang">
      <div className="space-y-3">
        <p className="text-sm text-muted">Nomor di teks diperbarui otomatis bila urutan berubah. Objek baru muncul di sini setelah dokumen tersimpan.</p>
        <Tabs value={kind} onChange={setKind} tabs={kinds.map((k) => ({ id: k.id, label: `${k.label} (${targets.filter((t) => t.kind === k.id).length})` }))} />
        {!list.length ? (
          <Empty>Belum ada {kinds.find((k) => k.id === kind)?.label.toLowerCase()} bernomor.</Empty>
        ) : (
          <ul className="max-h-72 space-y-1 overflow-y-auto">
            {list.map((t) => (
              <li key={t.id}>
                <button type="button" className="w-full rounded px-2 py-1.5 text-left text-sm hover:bg-background" onClick={() => onSubmit(t.id)}>
                  <b>{t.label}</b> <span className="text-muted">{t.text}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Dialog>
  );
}

export function FootnoteDialog({ open, initial, onClose, onSubmit }: { open: boolean; initial?: string; onClose: () => void; onSubmit: (text: string) => void }) {
  const [text, setText] = useState(initial ?? "");
  return (
    <Dialog open={open} onClose={onClose} title={initial !== undefined ? "Ubah catatan kaki" : "Sisipkan catatan kaki"}>
      <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); if (text.trim()) onSubmit(text.trim()); }}>
        <Field label="Isi catatan kaki">
          <textarea autoFocus rows={3} maxLength={2000} className={inputClass} value={text} onChange={(e) => setText(e.target.value)} />
        </Field>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={!text.trim()}>Simpan</Button>
        </div>
      </form>
    </Dialog>
  );
}
