"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import type { DocumentOut, DocumentSummary } from "@/lib/doc-types";
import { formatDate } from "@/lib/format";
import { errorMessage, useApi } from "@/lib/use-api";
import { Button, Dialog, Empty, ErrorBox, Field, inputClass, Loading } from "../ui";

type PublishedTemplate = { version_id: string; code: string; name: string; version: string; document_type: string; variant: string | null };

export function DocumentList() {
  const docs = useApi<DocumentSummary[]>("/documents");
  const [creating, setCreating] = useState(false);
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
    <section className="mt-10 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Dokumen saya</h2>
        <div className="flex items-center gap-3">
          <Link href="/references" className="text-sm text-accent underline">Pustaka referensi</Link>
          <Button variant="primary" onClick={() => setCreating(true)}>Dokumen baru</Button>
        </div>
      </div>
      <ErrorBox>{error || (docs.error && errorMessage(docs.error))}</ErrorBox>
      {docs.loading && !docs.data ? (
        <Loading />
      ) : !docs.data?.length ? (
        <Empty>Belum ada dokumen. Klik &ldquo;Dokumen baru&rdquo; dan pilih template prodi Anda.</Empty>
      ) : (
        <ul className="divide-y divide-border rounded-lg border border-border bg-surface">
          {docs.data.map((d) => (
            <li key={d.id} className="flex items-center justify-between gap-3 px-4 py-3">
              <Link href={`/documents/${d.id}`} className="min-w-0 flex-1 hover:text-accent">
                <p className="truncate font-medium">{d.title}</p>
                <p className="truncate text-xs text-muted">{d.template_name} · v{d.template_version} · diubah {formatDate(d.updated_at, true)}</p>
              </Link>
              <Button size="sm" variant="ghost" onClick={() => remove(d)}>Hapus</Button>
            </li>
          ))}
        </ul>
      )}
      <NewDocumentDialog open={creating} onClose={() => setCreating(false)} />
    </section>
  );
}

function NewDocumentDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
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
              <select name="template" required className={inputClass}>
                {templates.data.map((t) => (
                  <option key={t.version_id} value={t.version_id}>{t.name} (v{t.version})</option>
                ))}
              </select>
            </Field>
            <Field label="Judul tugas akhir" hint="dapat diubah nanti">
              <input name="title" className={inputClass} placeholder="Judul tugas akhir" />
            </Field>
            <p className="text-xs text-muted">Dokumen terkunci pada versi template ini; format tidak berubah walau template diperbarui.</p>
          </>
        )}
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={busy || !templates.data?.length}>Buat</Button>
        </div>
      </form>
    </Dialog>
  );
}
