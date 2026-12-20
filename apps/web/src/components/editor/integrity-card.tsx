"use client";

import { Check, ShieldCheck, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { errorMessage } from "@/lib/use-api";
import { Button, ErrorBox } from "../ui";

export type Anchor = { id: string; block_seq: number; calendar: string | null; created_at: string; ots_url: string; block_url: string };

type Integrity = {
  encrypted: boolean;
  algorithm: string;
  signature: string;
  chain: { ok: boolean; blocks: number; problem: string | null };
  revisions: { revision_no: number; created_at: string; sha256: string; block_seq: number | null; verified: boolean }[];
  renders: { kind: string; created_at: string; pdf_sha256: string; block_seq: number }[];
  all_verified: boolean;
  anchor: Anchor | null;
  anchor_pending: boolean;
};

/** Keamanan dokumen: enkripsi, buku besar bertanda tangan, cap waktu Bitcoin. Diperiksa di server saat diminta. */
export function IntegrityCard({ documentId }: { documentId: string }) {
  const [data, setData] = useState<Integrity>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function check() {
    setBusy(true);
    setError(undefined);
    try {
      setData(await api<Integrity>(`/documents/${documentId}/integrity`));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  const recorded = data?.revisions.filter((r) => r.block_seq !== null).length ?? 0;
  return (
    <section className="space-y-3 rounded-lg border border-border bg-surface p-3 text-sm">
      <div className="flex items-start gap-2">
        <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-muted" strokeWidth={1.5} />
        <div className="min-w-0 flex-1">
          <h3 className="font-medium">Keamanan dokumen</h3>
          <p className="text-xs text-muted">Isi dienkripsi saat tersimpan. Setiap revisi dan PDF tercatat di buku besar berantai yang dicap ke Bitcoin.</p>
        </div>
      </div>
      {!data ? (
        <Button size="sm" disabled={busy} onClick={check}>{busy ? "Memeriksa…" : "Periksa keaslian"}</Button>
      ) : (
        <div className="space-y-2" role="status">
          <p className={`flex items-center gap-2 font-medium ${data.all_verified ? "text-teal" : "text-danger"}`}>
            {data.all_verified ? <Check aria-hidden className="size-4" strokeWidth={1.5} /> : <TriangleAlert aria-hidden className="size-4" strokeWidth={1.5} />}
            {data.all_verified ? "Utuh, tidak ada yang diubah" : data.chain.problem ?? "Ada revisi yang tidak cocok dengan catatannya"}
          </p>
          <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
            <dt className="text-muted">Enkripsi</dt>
            <dd>{data.algorithm}</dd>
            <dt className="text-muted">Revisi tercatat</dt>
            <dd className="tabular-nums">{recorded} dari {data.revisions.length}, ditandatangani {data.signature}</dd>
            <dt className="text-muted">PDF tercatat</dt>
            <dd className="tabular-nums">{data.renders.length}</dd>
            <dt className="text-muted">Bitcoin</dt>
            <dd>
              {data.anchor ? (
                <>
                  Dicap {formatDate(data.anchor.created_at, true)}.{" "}
                  <a className="text-accent underline" href={data.anchor.block_url}>Blok</a>{" · "}
                  <a className="text-accent underline" href={data.anchor.ots_url}>Bukti .ots</a>
                </>
              ) : data.anchor_pending ? (
                "Menunggu pencapan berikutnya (otomatis, paling lama sekitar satu jam)"
              ) : (
                "Belum ada catatan"
              )}
            </dd>
          </dl>
          {data.anchor && (
            <p className="text-xs text-muted">
              Periksa mandiri: unggah kedua berkas di{" "}
              <a className="underline" href="https://opentimestamps.org" target="_blank" rel="noreferrer">opentimestamps.org</a>.
            </p>
          )}
          <Button size="sm" variant="ghost" disabled={busy} onClick={check}>{busy ? "Memeriksa…" : "Periksa ulang"}</Button>
        </div>
      )}
      <ErrorBox>{error}</ErrorBox>
    </section>
  );
}
