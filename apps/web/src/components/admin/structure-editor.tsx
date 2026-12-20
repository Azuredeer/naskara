"use client";

import { useMemo, useState } from "react";
import { api } from "@/lib/api";
import type { RuleHelp, SectionCatalogEntry, StructureItem } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Dialog, Empty, ErrorBox, Field, inputBase, inputClass, Notice } from "../ui";
import { PdfStructureDialog } from "./pdf-structure";

const PARAM_LABEL: Record<string, string> = {
  doc_type: "Jenis dokumen (mis. SKRIPSI)",
  purpose: "Kalimat tujuan",
  by_label: "Tulisan sebelum nama (mis. Oleh:)",
  logo_asset: "Kunci aset logo",
  institution_lines: "Blok institusi (satu baris per baris)",
  heading: "Judul halaman",
  identity: "Identitas (satu per baris, format Label|{field})",
  approve_label: "Tulisan sebelum tanda tangan pertama",
  signatures_1: "Tanda tangan baris 1 (format Jabatan|{nama}|NIP. {nip})",
  acknowledge_label: "Tulisan sebelum tanda tangan kedua",
  signatures_2: "Tanda tangan baris 2 (format Jabatan|{nama}|NIP. {nip})",
  footer: "Baris penutup",
  intro: "Kalimat pembuka",
  paragraphs: "Paragraf pernyataan (satu per baris)",
  place_date: "Tempat & tanggal",
  closing_label: "Tulisan sebelum tanda tangan",
  signer_name: "Nama penanda tangan",
  signer_id: "Identitas penanda tangan",
  keywords_field: "Field kata kunci",
};

const KIND_TEXT = (s: StructureItem) => (s.kind === "generated" ? `dibuat otomatis (${s.source})` : `ditulis mahasiswa (${s.render_as})`);

function nextChapterKey(items: StructureItem[]): string {
  const nums = items.map((i) => /^chapter_(\d+)$/.exec(i.key)?.[1]).filter(Boolean).map(Number);
  return `chapter_${(nums.length ? Math.max(...nums) : 0) + 1}`;
}

export function StructureEditor({ id, structure, editable, reload }: { id: string; structure: StructureItem[] | null; editable: boolean; reload: () => void }) {
  const catalog = useApi<SectionCatalogEntry[]>(editable ? "/templates/section-catalog" : null);
  const help = useApi<RuleHelp>(editable ? "/admin/rule-help" : null);
  const [items, setItems] = useState<StructureItem[]>(() => structure ?? []);
  const [sel, setSel] = useState<number | null>(null);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | string[]>();
  const [saved, setSaved] = useState(false);
  const [jsonOpen, setJsonOpen] = useState(false);
  const [pdfOpen, setPdfOpen] = useState(false);

  function change(next: StructureItem[], select: number | null = sel) {
    setItems(next);
    setSel(select);
    setDirty(true);
    setSaved(false);
  }

  function move(i: number, d: -1 | 1) {
    const j = i + d;
    if (j < 0 || j >= items.length) return;
    const next = [...items];
    [next[i], next[j]] = [next[j], next[i]];
    change(next, sel === i ? j : sel === j ? i : sel);
  }

  function remove(i: number) {
    if (!confirm(`Hapus bagian "${items[i].title ?? items[i].key}" dari struktur?`)) return;
    change(items.filter((_, k) => k !== i), null);
  }

  function add(type: string) {
    const entry = catalog.data?.find((c) => c.type === type);
    if (!entry) return;
    const item = structuredClone(entry.item);
    if (type === "chapter") item.key = nextChapterKey(items);
    else if (items.some((i) => i.key === item.key)) {
      setError(`Bagian "${entry.label}" sudah ada.`);
      return;
    }
    // Bab baru disisipkan setelah bab terakhir; lainnya di akhir sebelum bagian penutup bila ada.
    const lastChapter = items.map((i) => i.key).reduce((acc, k, idx) => (/^chapter_\d+$/.test(k) ? idx : acc), -1);
    const at = type === "chapter" && lastChapter >= 0 ? lastChapter + 1 : items.length;
    change([...items.slice(0, at), item, ...items.slice(at)], at);
  }

  async function save() {
    setBusy(true);
    setError(undefined);
    try {
      await api(`/admin/template-versions/${id}/structure`, { method: "PUT", body: JSON.stringify({ structure: items }) });
      setDirty(false);
      setSaved(true);
      reload();
    } catch (e) {
      const details = (e as { body?: { details?: unknown } }).body?.details;
      setError(Array.isArray(details) && details.length ? details.map(String) : errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  const groups = useMemo(() => [...new Set((catalog.data ?? []).map((c) => c.group))], [catalog.data]);
  const current = sel !== null ? items[sel] : undefined;

  return (
    <div className="space-y-3">
      {editable && (
        <div className="flex flex-wrap items-center gap-2">
          <select aria-label="Tambah bagian" className={`${inputBase} py-1.5`} value="" onChange={(e) => e.target.value && add(e.target.value)}>
            <option value="">+ Tambah bagian…</option>
            {groups.map((g) => (
              <optgroup key={g} label={g}>
                {catalog.data!.filter((c) => c.group === g).map((c) => <option key={c.type} value={c.type}>{c.label}</option>)}
              </optgroup>
            ))}
          </select>
          <span className="flex-1" />
          {saved && <span role="status" className="text-sm text-emerald-700">Struktur tersimpan.</span>}
          {dirty && <span className="text-sm text-amber-800">Ada perubahan belum disimpan</span>}
          <Button size="sm" onClick={() => setPdfOpen(true)}>Usulkan dari contoh PDF</Button>
          <Button size="sm" variant="ghost" onClick={() => setJsonOpen(true)}>Edit JSON (lanjutan)</Button>
          <Button size="sm" variant="primary" disabled={!dirty || busy} onClick={save}>{busy ? "Menyimpan…" : "Simpan struktur"}</Button>
        </div>
      )}
      {Array.isArray(error) ? (
        <div role="alert" className="rounded-md border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
          <p className="font-medium">Struktur belum valid:</p>
          <ul className="list-disc pl-5">{error.map((x) => <li key={x}>{x}</li>)}</ul>
        </div>
      ) : (
        <ErrorBox>{error}</ErrorBox>
      )}
      {!items.length ? (
        <Empty>Struktur kosong{editable ? ". Tambahkan bagian sesuai sistematika di peraturan." : " (diwarisi dari induk bila ada)."}</Empty>
      ) : (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
          <ol aria-label="Urutan bagian" className="divide-y divide-border self-start rounded-lg border border-border bg-surface shadow-card">
            {items.map((s, i) => (
              <li key={`${s.key}-${i}`} className={`flex items-center gap-2 px-3 py-2 text-sm ${sel === i ? "bg-accent/5" : ""}`}>
                <span className="w-6 text-right text-muted">{i + 1}</span>
                <button type="button" className="min-w-0 flex-1 text-left" onClick={() => setSel(sel === i ? null : i)} aria-expanded={sel === i}>
                  <span className="block truncate font-medium">{s.title || (typeof s.toc_title === "string" ? s.toc_title : "") || s.key}</span>
                  <span className="text-xs text-muted">{KIND_TEXT(s)}</span>
                </button>
                {s.required && <Badge tone="amber">wajib</Badge>}
                {editable && (
                  <span className="flex gap-0.5">
                    <button type="button" aria-label={`Naikkan ${s.key}`} className="px-1 text-muted hover:text-foreground disabled:opacity-30" disabled={i === 0} onClick={() => move(i, -1)}>↑</button>
                    <button type="button" aria-label={`Turunkan ${s.key}`} className="px-1 text-muted hover:text-foreground disabled:opacity-30" disabled={i === items.length - 1} onClick={() => move(i, 1)}>↓</button>
                    <button type="button" aria-label={`Hapus ${s.key}`} className="px-1 text-muted hover:text-danger" onClick={() => remove(i)}>✕</button>
                  </span>
                )}
              </li>
            ))}
          </ol>
          {current ? (
            <SectionForm
              key={`${sel}-${current.key}`}
              item={current}
              editable={editable}
              metadataFields={help.data?.metadata_fields ?? []}
              onChange={(next) => change(items.map((x, k) => (k === sel ? next : x)))}
            />
          ) : (
            <p className="text-sm text-muted">{editable ? "Pilih bagian di kiri untuk mengubah judul, isi wajib, dan teks baku halamannya." : "Pilih bagian untuk melihat rinciannya."}</p>
          )}
        </div>
      )}
      <JsonDialog open={jsonOpen} items={items} onClose={() => setJsonOpen(false)} onApply={(next) => { change(next, null); setJsonOpen(false); }} />
      <PdfStructureDialog
        open={pdfOpen}
        onClose={() => setPdfOpen(false)}
        onApply={(next) => {
          if (items.length && !confirm("Ganti struktur saat ini dengan usulan dari PDF? Perubahan belum tersimpan sampai Anda menekan Simpan struktur.")) return;
          change(next, null);
        }}
      />
    </div>
  );
}

function SectionForm({ item, editable, metadataFields, onChange }: { item: StructureItem; editable: boolean; metadataFields: string[]; onChange: (next: StructureItem) => void }) {
  const set = (k: string, v: unknown) => {
    const next: StructureItem = { ...item };
    if (v === undefined || v === "" || (Array.isArray(v) && !v.length)) delete next[k];
    else next[k] = v;
    onChange(next);
  };
  const params = (item.params ?? {}) as Record<string, string | string[]>;
  const setParam = (k: string, v: string | string[]) => set("params", { ...params, [k]: v });
  const ref = (item.source_ref ?? {}) as { page?: number | null; quote?: string | null };
  const editableSection = item.kind === "editable";
  const isList = ["list_of_tables", "list_of_figures", "list_of_appendices"].includes(String(item.source));
  const required = (item.requires_metadata as string[] | undefined) ?? [];
  const dis = !editable;

  return (
    <fieldset disabled={dis} aria-label={`Rincian ${item.key}`} className="space-y-3 rounded-lg border border-border bg-surface p-4 text-sm">
      <p className="font-mono text-xs text-muted">{item.key} · {KIND_TEXT(item)}</p>
      {(editableSection || item.source === "statement") && (
        <Field label="Judul bagian" hint={editableSection && item.render_as === "chapter" ? "mis. PENDAHULUAN" : undefined}>
          <input className={inputClass} maxLength={120} value={(item.title as string) ?? ""} onChange={(e) => set("title", e.target.value || null)} />
        </Field>
      )}
      <Field label="Teks di daftar isi" hint="kosongkan bila tidak masuk daftar isi">
        <input className={inputClass} maxLength={120} value={(item.toc_title as string) ?? ""} onChange={(e) => set("toc_title", e.target.value || null)} />
      </Field>
      <div className="flex flex-wrap gap-x-4 gap-y-1">
        <label className="flex items-center gap-1"><input type="checkbox" checked={!!item.required} onChange={(e) => set("required", e.target.checked || undefined)} /> Wajib ada</label>
        {editableSection && <label className="flex items-center gap-1"><input type="checkbox" checked={!!item.title_locked} onChange={(e) => set("title_locked", e.target.checked || undefined)} /> Judul ditetapkan peraturan</label>}
        <label className="flex items-center gap-1"><input type="checkbox" checked={!!item.hide_page_number} onChange={(e) => set("hide_page_number", e.target.checked || undefined)} /> Nomor halaman tidak dicetak</label>
        {item.render_as === "appendix" && <label className="flex items-center gap-1"><input type="checkbox" checked={!!item.repeatable} onChange={(e) => set("repeatable", e.target.checked || undefined)} /> Boleh lebih dari satu</label>}
      </div>
      {editableSection && (
        <div className="grid grid-cols-2 gap-3">
          <Field label="Jumlah minimal"><input type="number" min={0} className={inputClass} value={(item.min as number | undefined) ?? ""} onChange={(e) => set("min", e.target.value === "" ? undefined : Number(e.target.value))} /></Field>
          <Field label="Jumlah maksimal" hint="kosong = tak terbatas"><input type="number" min={1} className={inputClass} value={(item.max as number | null | undefined) ?? ""} onChange={(e) => set("max", e.target.value === "" ? null : Number(e.target.value))} /></Field>
        </div>
      )}
      {isList && (
        <Field label="Dibuat bila jumlah item minimal">
          <input type="number" min={0} className={inputClass} value={(item.min_items as number | undefined) ?? ""} onChange={(e) => set("min_items", e.target.value === "" ? undefined : Number(e.target.value))} />
        </Field>
      )}
      {item.render_as === "chapter" && (
        <Field label="Subjudul wajib/contoh" hint="satu per baris; dibuat otomatis di editor mahasiswa">
          <textarea rows={4} className={inputClass} value={((item.default_headings as string[]) ?? []).join("\n")}
            onChange={(e) => set("default_headings", e.target.value.split("\n").map((x) => x.trimEnd()).filter((x) => x.trim()))} />
        </Field>
      )}
      {Object.keys(params).length > 0 && (
        <div className="space-y-2 rounded-md border border-border p-3">
          <p className="font-medium">Teks baku halaman</p>
          <p className="text-xs text-muted">Gunakan isian dalam kurung kurawal untuk data mahasiswa, mis. <code>{"{author}"}</code>, <code>{"{study_program}"}</code>, <code>{"{faculty}"}</code>.</p>
          {Object.entries(params).map(([k, v]) => (
            <Field key={k} label={PARAM_LABEL[k] ?? k}>
              {Array.isArray(v) ? (
                <textarea rows={Math.min(6, Math.max(2, v.length))} className={`${inputClass} font-mono text-xs`} value={v.join("\n")}
                  onChange={(e) => setParam(k, e.target.value.split("\n"))} />
              ) : (
                <textarea rows={v.includes("\n") ? 3 : 1} className={inputClass} value={v} onChange={(e) => setParam(k, e.target.value)} />
              )}
            </Field>
          ))}
        </div>
      )}
      {item.kind === "generated" && metadataFields.length > 0 && Object.keys(params).length > 0 && (
        <details>
          <summary className="cursor-pointer text-sm">Data mahasiswa yang wajib terisi untuk halaman ini ({required.length})</summary>
          <div className="mt-2 grid grid-cols-2 gap-1">
            {metadataFields.map((f) => (
              <label key={f} className="flex items-center gap-1 font-mono text-xs">
                <input type="checkbox" checked={required.includes(f)}
                  onChange={(e) => set("requires_metadata", e.target.checked ? [...required, f] : required.filter((x) => x !== f))} />
                {f}
              </label>
            ))}
          </div>
        </details>
      )}
      <div className="grid grid-cols-[6rem_minmax(0,1fr)] gap-2 border-t border-border pt-3">
        <Field label="Hlm. peraturan"><input type="number" min={1} className={inputClass} value={ref.page ?? ""}
          onChange={(e) => set("source_ref", { ...ref, page: e.target.value ? Number(e.target.value) : null })} /></Field>
        <Field label="Dasar di peraturan" hint="kutipan sistematika/format halaman ini">
          <input className={inputClass} value={ref.quote ?? ""} onChange={(e) => set("source_ref", { ...ref, quote: e.target.value || null })} />
        </Field>
      </div>
      {!ref.quote && editable && <Notice>Catat dasar bagian ini di peraturan (halaman & kutipan) agar peninjau dapat memeriksanya.</Notice>}
    </fieldset>
  );
}

function JsonDialog({ open, items, onClose, onApply }: { open: boolean; items: StructureItem[]; onClose: () => void; onApply: (next: StructureItem[]) => void }) {
  return (
    <Dialog open={open} onClose={onClose} title="Edit struktur (JSON, lanjutan)" wide>
      {open && <JsonBody initial={JSON.stringify(items, null, 2)} onCancel={onClose} onApply={onApply} />}
    </Dialog>
  );
}

function JsonBody({ initial, onCancel, onApply }: { initial: string; onCancel: () => void; onApply: (next: StructureItem[]) => void }) {
  const [text, setText] = useState(initial);
  const [error, setError] = useState<string>();
  return (
    <div className="space-y-3">
      <p className="text-sm text-muted">Format mengikuti <code>structure</code> di template.schema.json. Perubahan diterapkan ke editor, lalu simpan seperti biasa.</p>
      <textarea aria-label="JSON struktur" rows={20} className={`${inputClass} font-mono text-xs`} value={text} onChange={(e) => setText(e.target.value)} />
      <ErrorBox>{error}</ErrorBox>
      <div className="flex justify-end gap-2">
        <Button onClick={onCancel}>Batal</Button>
        <Button variant="primary" onClick={() => {
          try {
            const parsed = JSON.parse(text);
            if (!Array.isArray(parsed)) throw new Error("bukan daftar");
            onApply(parsed as StructureItem[]);
          } catch {
            setError("Bukan daftar JSON yang valid.");
          }
        }}>Terapkan</Button>
      </div>
    </div>
  );
}
