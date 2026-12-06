"use client";

import { BookMarked, Clock3, FilePlus2, FileText, Plus, Trash2 } from "lucide-react";
import { motion } from "motion/react";
import Link from "next/link";
import { softSpring } from "../motion";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import type { DocumentOut, DocumentSummary } from "@/lib/doc-types";
import { formatDate } from "@/lib/format";
import { errorMessage, useApi } from "@/lib/use-api";
import { Button, Dialog, Empty, ErrorBox, Field, inputClass, Loading } from "../ui";

type PublishedTemplate = { version_id: string; code: string; name: string; version: string; document_type: string; variant: string | null };

export function DocumentList() {
  const docs = useApi<DocumentSummary[]>("/documents");
  // Dari Katalog template: /dashboard?template=<version_id> langsung membuka dialog dengan template itu.
  const preselect = useSearchParams().get("template") ?? undefined;
  const [creating, setCreating] = useState(!!preselect);
  const [error, setError] = useState<string>();

  async function remove(d: DocumentSummary) {
    if (!confirm(`Hapus dokumen "${d.title}"?`)) return;
    try {
      await api(`/documents/${d.id}`, { method: "DELETE" });
      docs.reload();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <section aria-labelledby="docs-title" className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="docs-title" className="text-lg font-semibold">Dokumen saya</h2>
          <p className="text-sm text-muted">Setiap dokumen mengikuti satu versi template prodi Anda.</p>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/references" className="inline-flex h-9 items-center gap-1.5 rounded-md border border-border bg-surface px-3.5 text-sm font-medium shadow-card hover:bg-subtle">
            <BookMarked aria-hidden className="size-4" /> Pustaka referensi
          </Link>
          <Button variant="primary" icon={Plus} onClick={() => setCreating(true)}>Dokumen baru</Button>
        </div>
      </div>
      <ErrorBox>{error || (docs.error && errorMessage(docs.error))}</ErrorBox>
      {docs.loading && !docs.data ? (
        <Loading />
      ) : !docs.data?.length ? (
        <Empty icon={FilePlus2} action={<Button variant="primary" icon={Plus} onClick={() => setCreating(true)}>Mulai dokumen pertama</Button>}>
          <p className="font-medium text-foreground">Belum ada dokumen</p>
          <p className="mt-1">Pilih template prodi Anda, beri judul, lalu mulai menulis. Format halaman, penomoran, dan daftar isi diatur otomatis.</p>
        </Empty>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {docs.data.map((d, i) => (
            <motion.li
              key={d.id}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ ...softSpring, delay: Math.min(i, 8) * 0.05 }}
              whileHover={{ y: -4 }}
              className="group relative flex flex-col rounded-2xl border-2 border-ink bg-surface shadow-pop"
            >
              <Link href={`/documents/${d.id}`} className="flex flex-1 flex-col gap-3 p-5">
                <span aria-hidden className="sticker grid size-11 place-items-center rounded-xl bg-pop-cyan text-ink transition-transform group-hover:-rotate-6 group-hover:scale-105"><FileText className="size-5" /></span>
                <span className="line-clamp-2 font-display text-[1.05rem] font-semibold leading-snug group-hover:text-accent">{d.title || "(tanpa judul)"}</span>
                {d.progress && (
                  <span className="space-y-1.5">
                    <span className="flex items-baseline justify-between text-xs font-semibold">
                      <span>Kelengkapan</span>
                      <span className="font-display text-base tabular-nums">{d.progress.percent}%</span>
                    </span>
                    <span role="progressbar" aria-valuenow={d.progress.percent} aria-valuemin={0} aria-valuemax={100} aria-label={`Kelengkapan ${d.title}`}
                      className="block h-3 overflow-hidden rounded-full border-2 border-ink bg-surface">
                      <span className={`block h-full ${d.progress.percent === 100 ? "bg-pop-lime" : "bg-pop-yellow"} border-r-2 border-ink transition-[width] duration-700`} style={{ width: `${Math.max(d.progress.percent, 3)}%` }} />
                    </span>
                    <span className="block text-[11px] text-muted">
                      Bagian {d.progress.sections_written}/{d.progress.sections_total} ditulis · Data {d.progress.data_filled}/{d.progress.data_total} terisi
                    </span>
                  </span>
                )}
                <span className="mt-auto space-y-0.5 text-xs text-muted">
                  <span className="block truncate">{d.template_name} · v{d.template_version}</span>
                  <span className="flex items-center gap-1"><Clock3 aria-hidden className="size-3" /> Diubah {formatDate(d.updated_at, true)}</span>
                </span>
              </Link>
              <div className="flex items-center justify-between border-t border-border px-5 py-2">
                <Link href={`/documents/${d.id}`} className="text-sm font-medium text-accent hover:underline" tabIndex={-1} aria-hidden>Lanjut menulis →</Link>
                <button type="button" onClick={() => remove(d)} aria-label={`Hapus ${d.title}`} title="Hapus dokumen"
                  className="grid size-8 place-items-center rounded-md text-muted hover:bg-red-50 hover:text-danger">
                  <Trash2 aria-hidden className="size-4" />
                </button>
              </div>
            </motion.li>
          ))}
        </ul>
      )}
      <NewDocumentDialog open={creating} preselect={preselect} onClose={() => setCreating(false)} />
    </section>
  );
}

function NewDocumentDialog({ open, preselect, onClose }: { open: boolean; preselect?: string; onClose: () => void }) {
  const router = useRouter();
  const templates = useApi<PublishedTemplate[]>(open ? "/templates/published" : null);
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(undefined);
    try {
      const d = await api<DocumentOut>("/documents", {
        method: "POST",
        body: JSON.stringify({ template_version_id: f.get("template"), title: f.get("title") }),
      });
      onClose();
      router.push(`/documents/${d.id}`);
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} title="Dokumen baru">
      <form onSubmit={submit} className="space-y-3">
        {templates.loading && !templates.data ? (
          <Loading />
        ) : !templates.data?.length ? (
          <Empty>Belum ada template yang terbit. Template prodi harus diverifikasi dan diterbitkan admin terlebih dahulu.</Empty>
        ) : (
          <>
            <Field label="Template">
              <select name="template" required className={inputClass} defaultValue={templates.data.some((t) => t.version_id === preselect) ? preselect : undefined}>
                {templates.data.map((t) => (
                  <option key={t.version_id} value={t.version_id}>{t.name} (v{t.version})</option>
                ))}
              </select>
            </Field>
            <Field label="Judul tugas akhir" hint="dapat diubah nanti">
              <input name="title" className={inputClass} placeholder="Judul tugas akhir" />
            </Field>
            <p className="text-xs text-muted">
              Dokumen terkunci pada versi template ini; format tidak berubah walau template diperbarui.{" "}
              <Link href="/templates" className="font-medium text-accent hover:underline">Lihat katalog template</Link>
            </p>
          </>
        )}
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={busy || !templates.data?.length}>{busy ? "Membuat…" : "Buat"}</Button>
        </div>
      </form>
    </Dialog>
  );
}
