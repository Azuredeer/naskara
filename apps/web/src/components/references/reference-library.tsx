"use client";

import Link from "next/link";
import { useState } from "react";
import { api } from "@/lib/api";
import { formatReferenceLine, type Reference } from "@/lib/editor/citation-format";
import { errorMessage, useApi } from "@/lib/use-api";
import { ReferenceForm } from "../editor/academic-dialogs";
import { Button, Dialog, Empty, ErrorBox, inputClass, Loading } from "../ui";
import { BibtexImport } from "./bibtex-import";

export function ReferenceLibrary() {
  const [q, setQ] = useState("");
  const refs = useApi<Reference[]>("/references");
  const [editing, setEditing] = useState<Reference | "new" | null>(null);
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState<string>();
  const shown = (refs.data ?? []).filter((r) => !q.trim() || formatReferenceLine(r).toLowerCase().includes(q.trim().toLowerCase()));

  async function remove(r: Reference) {
    if (!confirm(`Hapus referensi "${r.title}"?`)) return;
    setError(undefined);
    try {
      await api(`/references/${r.id}`, { method: "DELETE" });
      refs.reload();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <div className="space-y-5">
      <Link href="/dashboard" className="text-sm text-muted hover:text-foreground">← Dashboard</Link>
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Pustaka referensi</h1>
          <p className="mt-1 text-sm text-muted">Dipakai untuk sitasi di semua dokumen Anda. Daftar pustaka di PDF dibuat otomatis dari referensi yang dikutip.</p>
        </div>
        <div className="flex gap-2">
          <Button onClick={() => setImporting(true)}>Impor BibTeX</Button>
          <Button variant="primary" onClick={() => setEditing("new")}>Tambah referensi</Button>
        </div>
      </div>
      <input className={inputClass} placeholder="Cari penulis, judul, tahun…" value={q} onChange={(e) => setQ(e.target.value)} />
      <ErrorBox>{error}</ErrorBox>
      {refs.loading && !refs.data ? (
        <Loading />
      ) : !shown.length ? (
        <Empty>{refs.data?.length ? "Tidak ada yang cocok." : "Belum ada referensi."}</Empty>
      ) : (
        <ul className="divide-y divide-border rounded-lg border border-border bg-surface">
          {shown.map((r) => (
            <li key={r.id} className="flex items-start justify-between gap-3 px-4 py-3 text-sm">
              <span>
                {formatReferenceLine(r)}
                {r.doi && <span className="block text-xs text-muted">doi:{r.doi}</span>}
              </span>
              <span className="flex shrink-0 gap-1">
                <Button size="sm" variant="ghost" onClick={() => setEditing(r)}>Ubah</Button>
                <Button size="sm" variant="ghost" onClick={() => remove(r)}>Hapus</Button>
              </span>
            </li>
          ))}
        </ul>
      )}
      <Dialog open={importing} onClose={() => setImporting(false)} title="Impor dari BibTeX" wide>
        {importing && <BibtexImport onDone={() => refs.reload()} />}
      </Dialog>
      <Dialog open={!!editing} onClose={() => setEditing(null)} title={editing === "new" ? "Tambah referensi" : "Ubah referensi"} wide>
        {editing && (
          <ReferenceForm
            key={editing === "new" ? "new" : editing.id}
            initial={editing === "new" ? undefined : editing}
            onSaved={() => {
              setEditing(null);
              refs.reload();
            }}
            onManySaved={() => {
              setEditing(null);
              refs.reload();
            }}
          />
        )}
      </Dialog>
    </div>
  );
}
