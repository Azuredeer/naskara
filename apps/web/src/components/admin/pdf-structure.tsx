"use client";

import { FileSearch } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import type { StructureItem } from "@/lib/types";
import { errorMessage } from "@/lib/use-api";
import { Button, Dialog, ErrorBox, Notice } from "../ui";

export type PdfProposal = {
  source: "toc" | "headings" | "none";
  toc_page: number | null;
  page_count: number;
  structure: StructureItem[];
  notes: string[];
  errors: string[];
};

/** Baca contoh PDF (TA yang diterima / template resmi) di server dan kembalikan usulan struktur. */
export function proposeFromPdf(file: File, includeHeadings: boolean): Promise<PdfProposal> {
  const body = new FormData();
  body.append("file", file);
  body.append("include_headings", includeHeadings ? "true" : "false");
  return api<PdfProposal>("/admin/templates/structure-from-pdf", { method: "POST", body });
}

const itemLabel = (s: StructureItem) => (s.kind === "editable" && s.render_as === "chapter" ? `Bab: ${s.title ?? ""}` : (s.title ?? s.toc_title ?? s.key));

/** Ringkasan usulan: bagian berurutan, subbab awal, dan catatan yang perlu ditinjau. */
export function ProposalSummary({ p }: { p: PdfProposal }) {
  return (
    <div className="space-y-2 text-sm">
      <p className="text-muted">
        {p.source === "toc" ? `Dibaca dari daftar isi (halaman ${p.toc_page} dari ${p.page_count}).` : p.source === "headings" ? `Dibaca dari judul tiap halaman (${p.page_count} halaman, tanpa daftar isi).` : "Tidak ada bagian yang terbaca."}
        {p.structure.length > 0 && ` ${p.structure.length} bagian.`}
      </p>
      {p.structure.length > 0 && (
        <ol className="max-h-64 space-y-1 overflow-y-auto rounded-md border border-border bg-background p-3">
          {p.structure.map((s, i) => (
            <li key={s.key} className="flex gap-3">
              <span className="w-5 shrink-0 text-right font-mono text-xs leading-5 text-faint tabular-nums">{i + 1}</span>
              <span>
                {itemLabel(s)}
                {!!s.default_headings?.length && <span className="block text-xs text-muted">{s.default_headings.join(" · ")}</span>}
              </span>
            </li>
          ))}
        </ol>
      )}
      {p.notes.length > 0 && (
        <ul className="list-disc space-y-0.5 pl-5 text-xs text-muted">{p.notes.slice(0, 8).map((n) => <li key={n}>{n}</li>)}</ul>
      )}
      {p.errors.length > 0 && <ErrorBox>{p.errors.join("; ")}</ErrorBox>}
    </div>
  );
}

/** Pemilih berkas + baca usulan. Dipakai di dialog editor struktur dan dialog template baru. */
export function PdfProposalPicker({ onProposal }: { onProposal: (p: PdfProposal | undefined) => void }) {
  const [file, setFile] = useState<File>();
  const [headings, setHeadings] = useState(true);
  const [proposal, setProposal] = useState<PdfProposal>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function read(f: File | undefined = file, withHeadings = headings) {
    if (!f) return;
    setBusy(true);
    setError(undefined);
    try {
      const p = await proposeFromPdf(f, withHeadings);
      setProposal(p);
      onProposal(p.structure.length && !p.errors.length ? p : undefined);
    } catch (e) {
      setError(errorMessage(e));
      setProposal(undefined);
      onProposal(undefined);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <label className="flex cursor-pointer items-center gap-3 rounded-lg border border-dashed border-border-strong bg-surface px-4 py-4 transition-colors hover:bg-subtle">
        <FileSearch aria-hidden className="size-5 shrink-0 text-muted" strokeWidth={1.5} />
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{busy ? "Membaca PDF…" : file?.name ?? "Pilih contoh PDF"}</span>
          <span className="block text-xs text-muted">TA yang sudah diterima atau PDF template resmi fakultas, maks. 60 MB</span>
        </span>
        <input
          type="file"
          accept="application/pdf,.pdf"
          className="sr-only"
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (!f) return;
            setFile(f);
            void read(f);
          }}
        />
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={headings}
          onChange={(e) => {
            setHeadings(e.target.checked);
            void read(file, e.target.checked);
          }}
        />
        Pakai subbab di PDF (1.1, 1.2, …) sebagai subjudul awal tiap bab
      </label>
      <ErrorBox>{error}</ErrorBox>
      {proposal && <ProposalSummary p={proposal} />}
    </div>
  );
}

/** Dialog di editor struktur: ganti struktur dengan usulan dari PDF (belum tersimpan sampai admin menyimpan). */
export function PdfStructureDialog({ open, onClose, onApply }: { open: boolean; onClose: () => void; onApply: (s: StructureItem[]) => void }) {
  const [proposal, setProposal] = useState<PdfProposal>();
  return (
    <Dialog open={open} onClose={onClose} title="Usulkan struktur dari contoh PDF" wide>
      <div className="space-y-4">
        <Notice>
          Naskara membaca daftar isi (atau judul tiap halaman) lalu menyusun urutan bagian, judul bab, dan subbab. Nilai format seperti
          margin, huruf, dan spasi tetap diambil dari pedoman, bukan dari PDF ini.
        </Notice>
        <PdfProposalPicker onProposal={setProposal} />
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button
            variant="primary"
            disabled={!proposal}
            onClick={() => {
              if (proposal) onApply(proposal.structure);
              onClose();
            }}
          >
            Pakai struktur ini
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
