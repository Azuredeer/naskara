"use client";

// Tampilan panduan bagian untuk mahasiswa: kotak "Apa yang ditulis di sini", halaman otomatis dengan daftar data
// yang dibutuhkan (✓/✗), dan daftar isi yang hidup (bisa diklik & judulnya bisa disesuaikan langsung).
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
        <p className="text-xs font-medium uppercase tracking-wide text-muted">Halaman otomatis</p>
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
                  <span aria-hidden className={ok ? "text-green-700" : "text-amber-700"}>{ok ? "✓" : "✗"}</span>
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
