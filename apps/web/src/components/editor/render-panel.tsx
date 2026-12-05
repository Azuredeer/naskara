"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError, api } from "@/lib/api";
import type { RenderJob } from "@/lib/doc-types";
import { formatDate } from "@/lib/format";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Dialog, Empty, ErrorBox } from "../ui";
import { friendly } from "@/lib/editor/issues";
import { rememberRenderJob } from "@/lib/feedback";
import type { GoTo } from "./panels";

const STATUS: Record<RenderJob["status"], { label: string; tone: "gray" | "amber" | "green" | "red" }> = {
  queued: { label: "Mengantre", tone: "gray" },
  running: { label: "Sedang dibuat", tone: "amber" },
  succeeded: { label: "Selesai", tone: "green" },
  failed: { label: "Gagal", tone: "red" },
  cancelled: { label: "Dibatalkan", tone: "gray" },
};

export const pdfUrl = (job: RenderJob, download = false) => `/api/v1/renders/${job.id}/pdf${download ? "?download=1" : ""}`;

export function RenderPanel({
  documentId,
  flush,
  onShowCompleteness,
  onGoTo,
}: {
  documentId: string;
  flush: () => Promise<boolean>;
  onShowCompleteness: () => void;
  onGoTo: GoTo;
}) {
  const history = useApi<RenderJob[]>(`/documents/${documentId}/renders`);
  const [current, setCurrent] = useState<RenderJob>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [incomplete, setIncomplete] = useState<string[]>();
  const [viewing, setViewing] = useState<RenderJob>();
  const [nodeGone, setNodeGone] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  // Pantau job yang belum selesai.
  useEffect(() => {
    if (!current || !["queued", "running"].includes(current.status)) return;
    timer.current = setTimeout(async () => {
      try {
        const j = await api<RenderJob>(`/renders/${current.id}`);
        setCurrent(j);
        if (!["queued", "running"].includes(j.status)) history.reload();
      } catch (e) {
        setError(errorMessage(e));
      }
    }, 2000);
    return () => clearTimeout(timer.current);
  }, [current, history]);

  async function render(kind: RenderJob["kind"]) {
    setBusy(true);
    setError(undefined);
    setIncomplete(undefined);
    try {
      if (!(await flush())) throw new Error("Perubahan terakhir belum tersimpan; tunggu status Tersimpan lalu coba lagi.");
      const job = await api<RenderJob>(`/documents/${documentId}/renders`, { method: "POST", body: JSON.stringify({ kind }) });
      setCurrent(job);
      setNodeGone(false);
      rememberRenderJob(documentId, job.id);
      history.reload();
    } catch (e) {
      if (e instanceof ApiError && e.body.code === "document_incomplete") {
        setIncomplete(Array.isArray(e.body.details) ? (e.body.details as string[]) : []);
      } else {
        setError(errorMessage(e));
      }
    } finally {
      setBusy(false);
    }
  }

  const working = current && ["queued", "running"].includes(current.status);

  return (
    <div className="space-y-4 text-sm">
      <div className="flex gap-2">
        <Button variant="primary" size="sm" disabled={busy || working} onClick={() => render("preview")}>Buat pratinjau PDF</Button>
        <Button size="sm" disabled={busy || working} onClick={() => render("export")}>Ekspor PDF</Button>
      </div>
      <p className="text-xs text-muted">
        PDF dibuat dari versi tersimpan saat ini dan mengikuti format template. Pratinjau disimpan 24 jam; ekspor disimpan permanen.
      </p>
      <ErrorBox>{error}</ErrorBox>
      {incomplete && (
        <div className="space-y-2 rounded-md border border-amber-200 bg-amber-50 p-3 text-amber-900">
          <p className="font-medium">Dokumen belum lengkap untuk dibuat PDF.</p>
          <ul className="list-disc space-y-0.5 pl-5">
            {incomplete.slice(0, 5).map((m) => <li key={m}>{friendly(m)}</li>)}
          </ul>
          {incomplete.length > 5 && <p>…dan {incomplete.length - 5} lainnya.</p>}
          <button type="button" className="font-medium underline" onClick={onShowCompleteness}>Buka panel Kelengkapan</button>
        </div>
      )}
      {current && (
        <div role="status" className="space-y-2 rounded-md border border-border p-3">
          <div className="flex items-center justify-between">
            <span>{current.kind === "export" ? "Ekspor" : "Pratinjau"} · revisi #{current.revision_no}</span>
            <Badge tone={STATUS[current.status].tone}>{STATUS[current.status].label}</Badge>
          </div>
          {working && <p className="text-muted">Membuat PDF… biasanya kurang dari satu menit.</p>}
          {current.status === "failed" && (
            <div className="space-y-1">
              <p className="text-danger">{current.error_message ?? "Gagal membuat PDF."}</p>
              {current.error_node_id && (
                <button type="button" className="font-medium text-accent underline" onClick={() => setNodeGone(!onGoTo({ node_id: current.error_node_id }))}>
                  Tunjukkan bagian penyebabnya
                </button>
              )}
              {nodeGone && <p className="text-xs text-muted">Bagian tersebut sudah diubah atau dihapus. Coba buat PDF lagi.</p>}
              <p className="text-xs text-muted">Masih gagal? Laporkan lewat tombol Umpan balik di atas.</p>
            </div>
          )}
          {current.status === "succeeded" && current.pdf_available && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-muted">{current.page_count} halaman</span>
              <Button size="sm" variant="primary" onClick={() => setViewing(current)}>Buka PDF</Button>
              <a className="text-accent underline" href={pdfUrl(current, true)}>Unduh</a>
            </div>
          )}
        </div>
      )}

      <div>
        <p className="mb-1 font-medium">Riwayat</p>
        {!history.data?.length ? (
          <Empty>Belum pernah dibuat PDF.</Empty>
        ) : (
          <ul className="divide-y divide-border">
            {history.data.map((j) => (
              <li key={j.id} className="flex items-center justify-between gap-2 py-1.5">
                <span>
                  <span>{j.kind === "export" || j.expires_at === null ? "Ekspor" : "Pratinjau"} #{j.revision_no}</span>{" "}
                  <Badge tone={STATUS[j.status].tone}>{STATUS[j.status].label}</Badge>
                  <span className="block text-xs text-muted">{formatDate(j.requested_at, true)}{j.page_count ? ` · ${j.page_count} hlm.` : ""}</span>
                </span>
                {j.pdf_available && (
                  <span className="flex gap-2 text-xs">
                    <button type="button" className="text-accent underline" onClick={() => setViewing(j)}>Buka</button>
                    <a className="text-accent underline" href={pdfUrl(j, true)}>Unduh</a>
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>

      <Dialog open={!!viewing} onClose={() => setViewing(undefined)} title={`PDF · revisi #${viewing?.revision_no ?? ""}`} full>
        {viewing && <iframe title="Pratinjau PDF" src={pdfUrl(viewing)} className="h-[80vh] w-full rounded border border-border" />}
      </Dialog>
    </div>
  );
}
