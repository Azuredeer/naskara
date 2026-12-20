"use client";

// Tampilan panduan bagian untuk mahasiswa: kotak "Apa yang ditulis di sini", halaman otomatis dengan daftar data
// yang dibutuhkan (✓/✗), dan daftar isi yang hidup (bisa diklik & judulnya bisa disesuaikan langsung).
import { Check, ChevronDown, Info, X } from "lucide-react";
import { Button } from "@/components/ui";
import type { Metadata } from "@/lib/doc-types";
import { META_LABEL } from "@/lib/editor/issues";
import { type Guide, type OutlineEntry, metaFilled } from "@/lib/editor/section-guide";
import type { StructureItem } from "@/lib/types";

export function GuideBox({ guide }: { guide: Guide }) {
  return (
    <div role="note" aria-label="Panduan bagian" className="rounded-md border border-accent/30 bg-accent/5 px-4 py-3 text-sm">
      <p className="font-medium text-accent">Apa yang ditulis di sini?</p>
      <p className="mt-0.5">{guide.what}</p>
      {guide.tips.length > 0 && (
        <ul className="mt-1 list-disc pl-5 text-muted">
          {guide.tips.map((t) => <li key={t}>{t}</li>)}
        </ul>
      )}
    </div>
  );
}

const metaLabel = (path: string) =>
  META_LABEL[path] ?? path.replace(/^supervisors\.(\d+)\.name$/, (_, i: string) => `Pembimbing ${Number(i) + 1}`).replace(/\.name$/, "").replace(/_/g, " ");

export function GeneratedPageView({ item, guide, metadata, onOpenMetadata }: { item: StructureItem; guide: Guide; metadata: Metadata; onOpenMetadata: () => void }) {
  const needs = (item.requires_metadata as string[] | undefined) ?? [];
  const missing = needs.filter((p) => !metaFilled(metadata as Record<string, unknown>, p));
  return (
    <div className="space-y-4">
      <div>
        <p className="text-xs text-muted">Halaman otomatis</p>
        <h1 className="text-xl font-semibold">{guide.label}</h1>
      </div>
      <GuideBox guide={guide} />
      {needs.length > 0 && (
        <section aria-label="Data yang dibutuhkan" className="rounded-md border border-border bg-surface p-4">
          <div className="mb-2 flex items-center justify-between gap-3">
            <h2 className="font-medium">Data yang dipakai halaman ini</h2>
            <span className={`text-sm ${missing.length ? "text-amber-700" : "text-green-700"}`}>
              {missing.length ? `${missing.length} belum diisi` : "Lengkap"}
            </span>
          </div>
          <ul className="grid gap-1 text-sm sm:grid-cols-2">
            {needs.map((p) => {
              const ok = !missing.includes(p);
              return (
                <li key={p} className="flex items-center gap-2">
                  {ok ? <Check aria-hidden className="size-4 text-teal" strokeWidth={1.75} /> : <X aria-hidden className="size-4 text-warning" strokeWidth={1.75} />}
                  <span className={ok ? "" : "font-medium"}>{metaLabel(p)}</span>
                  <span className="sr-only">{ok ? "sudah diisi" : "belum diisi"}</span>
                </li>
              );
            })}
          </ul>
          <Button size="sm" className="mt-3" onClick={onOpenMetadata}>Isi data dokumen</Button>
        </section>
      )}
    </div>
  );
}

export function OutlineView({ entries, numbering, onGo, onRename }: {
  entries: OutlineEntry[];
  numbering: Record<string, { number: string; label: string }>;
  onGo: (e: OutlineEntry) => void;
  onRename?: (e: OutlineEntry, text: string) => void;
}) {
  return (
    <section aria-label="Daftar isi" className="rounded-md border border-border bg-surface p-4">
      <p className="mb-3 text-sm text-muted">
        Daftar isi diperbarui otomatis saat Anda menambah atau mengubah subjudul. Ubah judul subjudul langsung di sini, atau klik
        <span className="font-medium"> Buka</span> untuk menulis isinya. Nomor halaman diisi saat PDF dibuat.
      </p>
      <ol className="space-y-0.5">
        {entries.map((e, i) => {
          const number = (e.nodeId && numbering[e.nodeId]?.number) || e.number;
          const editable = !!onRename && !!e.nodeId;
          return (
            <li key={`${e.sectionId}-${e.nodeId ?? i}`} className="group flex items-center gap-2" style={{ paddingLeft: `${e.level * 1.5}rem` }}>
              <span className={`shrink-0 tabular-nums ${e.level === 0 ? "font-semibold" : "text-muted"}`}>{number}</span>
              {editable ? (
                <input
                  aria-label={`Judul subjudul ${number}`}
                  className="min-w-0 flex-1 rounded border border-transparent bg-transparent px-1 py-0.5 hover:border-border focus:border-accent focus:outline-none"
                  value={e.text}
                  placeholder="(subjudul kosong)"
                  onChange={(ev) => onRename!(e, ev.target.value)}
                />
              ) : (
                <span className={`min-w-0 flex-1 truncate px-1 py-0.5 ${e.level === 0 ? "font-semibold" : ""}`}>{e.text || "(tanpa judul)"}</span>
              )}
              {!e.sectionId.startsWith("generated:") && (
                <button type="button" className="shrink-0 text-xs text-accent opacity-60 hover:underline group-hover:opacity-100" onClick={() => onGo(e)}
                  aria-label={`Buka ${e.text || number}`}>
                  Buka
                </button>
              )}
              {e.sectionId.startsWith("generated:") && <span className="shrink-0 text-xs text-muted">otomatis</span>}
            </li>
          );
        })}
      </ol>
    </section>
  );
}

/** Panduan bagian dilipat menjadi satu baris kecil di dalam kertas; dibuka bila perlu. */
export function GuideLine({ guide, onOpenMetadata, keywords }: { guide: Guide; onOpenMetadata?: () => void; keywords?: boolean }) {
  return (
    <details className="group mx-auto mb-8 max-w-xl text-center font-sans text-sm">
      <summary className="mx-auto inline-flex cursor-pointer list-none items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium text-muted transition-colors hover:bg-subtle hover:text-foreground [&::-webkit-details-marker]:hidden">
        <Info aria-hidden className="size-3.5" /> Panduan bagian ini
        <ChevronDown aria-hidden className="size-3.5 transition-transform group-open:rotate-180" />
      </summary>
      <div role="note" aria-label="Panduan bagian" className="mt-3 rounded-xl bg-accent-soft/60 px-4 py-3 text-left text-[13px] leading-relaxed">
        <p>{guide.what}</p>
        {guide.tips.length > 0 && (
          <ul className="mt-1.5 list-disc space-y-0.5 pl-5 text-muted">
            {guide.tips.map((t) => <li key={t}>{t}</li>)}
          </ul>
        )}
        {keywords && onOpenMetadata && (
          <button type="button" onClick={onOpenMetadata} aria-label="Isi kata kunci di data dokumen" className="mt-2 font-medium text-accent hover:underline">
            Isi kata kunci →
          </button>
        )}
      </div>
    </details>
  );
}

export type CitedRef = { id: string; line: string | null; places: { sectionId: string; label: string }[] };

/** Halaman Daftar pustaka di editor: referensi yang sudah dikutip (urut abjad) dan bagian tempat mengutipnya. */
export function CitedReferencesView({ items, onGo }: { items: CitedRef[]; onGo: (sectionId: string) => void }) {
  if (!items.length) {
    return (
      <section aria-label="Referensi dikutip" className="rounded-2xl border border-dashed border-border-strong bg-surface/60 p-6 text-center text-sm text-muted">
        Belum ada sitasi. Klik <b>Sitasi</b> di toolbar saat menulis; referensi yang dikutip otomatis muncul di sini dan di PDF.
      </section>
    );
  }
  return (
    <section aria-label="Referensi dikutip" className="paper rounded-xl border border-border bg-surface px-6 py-8 sm:px-10">
      <p className="mb-4 font-sans text-xs text-muted">{items.length} referensi dikutip · format akhir mengikuti gaya sitasi template di PDF</p>
      <ol className="space-y-3">
        {items.map((r) => (
          <li key={r.id} className="text-[15px] leading-relaxed" style={{ paddingLeft: "1.25cm", textIndent: "-1.25cm", fontFamily: '"Times New Roman", serif' }}>
            {r.line ?? <span className="font-sans text-danger">Referensi sudah dihapus dari pustaka — perbaiki sitasinya</span>}
            <span className="ml-2 inline-flex flex-wrap gap-1 align-middle font-sans" style={{ textIndent: 0 }}>
              {r.places.map((p) => (
                <button key={p.sectionId} type="button" onClick={() => onGo(p.sectionId)} className="rounded-full bg-subtle px-2 py-0.5 text-[11px] text-muted hover:bg-accent-soft hover:text-accent">
                  dikutip di {p.label}
                </button>
              ))}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

export type FloatItem = { id: string; label: string; text: string };

/** Halaman Daftar tabel / Daftar gambar di editor: diperbarui otomatis dari judul tabel/gambar yang disisipkan. */
export function FloatsListView({ kind, items, onGo }: { kind: "table" | "figure"; items: FloatItem[]; onGo: (id: string) => void }) {
  const noun = kind === "table" ? "tabel" : "gambar";
  if (!items.length) {
    return (
      <section aria-label={`Daftar ${noun}`} className="rounded-2xl border border-dashed border-border-strong bg-surface p-6 text-center text-sm text-muted">
        Belum ada {noun} bernomor. Sisipkan lewat <b>Sisipkan → {kind === "table" ? "Tabel" : "Gambar"}</b> dan beri judul; {noun} langsung muncul di sini dan di PDF.
      </section>
    );
  }
  return (
    <section aria-label={`Daftar ${noun}`} className="paper rounded-xl border bg-surface px-6 py-8 sm:px-10">
      <p className="mb-4 font-sans text-xs text-muted">{items.length} {noun} · nomor halaman diisi saat PDF dibuat</p>
      <ol className="space-y-2" style={{ fontFamily: '"Times New Roman", serif' }}>
        {items.map((it) => (
          <li key={it.id} className="group flex items-baseline gap-2 text-[15px]">
            <span className="shrink-0 font-semibold">{it.label}.</span>
            <span className={`min-w-0 flex-1 ${it.text ? "" : "font-sans text-sm text-danger"}`}>{it.text || `Judul ${noun} belum diisi`}</span>
            <span aria-hidden className="hidden flex-1 border-b border-dotted border-border-strong sm:block" />
            <button type="button" onClick={() => onGo(it.id)} className="shrink-0 font-sans text-xs text-accent hover:underline" aria-label={`Buka ${it.label}`}>
              Buka
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}
