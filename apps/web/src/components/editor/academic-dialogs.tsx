"use client";

import { use, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { formatCitation, formatReferenceLine, type Reference } from "@/lib/editor/citation-format";
import { errorMessage } from "@/lib/use-api";
import { Button, Dialog, Empty, ErrorBox, Field, inputClass, Tabs } from "../ui";
import { PasteCitation } from "../references/paste-citation";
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
        <Tabs<"pick" | "new"> value={tab} onChange={setTab} tabs={[{ id: "pick", label: `Pustaka saya (${references.length})` }, { id: "new", label: "Tambah / tempel dari Google Scholar" }]} />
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
            onManySaved={(refs) => {
              setSelected((s) => [...s, ...refs.map((r) => r.id)]);
              setTab("pick");
            }}
          />
        )}
      </div>
    </Dialog>
  );
}

/** Form referensi baru/ubah. Penulis ditulis satu per baris: "Keluarga, Nama" atau nama organisasi. */
export function ReferenceForm({ initial, onSaved, onManySaved }: { initial?: Reference; onSaved: (r: Reference) => void; onManySaved?: (refs: Reference[]) => void }) {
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
        <PasteCitation
          onFound={(ref) => {
            setPrefill(ref);
            setType(ref.type ?? "article");
            setFormKey((k) => k + 1);
          }}
          onManyImported={(refs) => {
            reloadReferences();
            onManySaved?.(refs);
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
