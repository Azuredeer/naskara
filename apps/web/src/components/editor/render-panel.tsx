"use client";

import { Check, FileDown } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { ApiError, api } from "@/lib/api";
import type { RenderJob } from "@/lib/doc-types";
import { formatDate } from "@/lib/format";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Dialog, Empty, ErrorBox, Spinner } from "../ui";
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

const KIND_LABEL: Record<RenderJob["kind"], string> = { draft: "Draf", preview: "Preview", export: "Ekspor" };

export const pdfUrl = (job: RenderJob, download = false, parts?: string[]) => {
  const q = new URLSearchParams();
  if (download) q.set("download", "1");
  if (parts?.length) q.set("parts", parts.join(","));
  const s = q.toString();
  return `/api/v1/renders/${job.id}/pdf${s ? `?${s}` : ""}`;
};

/** Ekspor sebagian: pilih bagian dokumen yang diunduh. Halaman dipotong dari PDF utuh, jadi nomor halaman,
 *  daftar isi, dan rujukan tetap sama seperti dokumen lengkap. */
function PartsDialog({ job, onClose }: { job: RenderJob | undefined; onClose: () => void }) {
  const parts = job?.parts ?? [];
  const [chosen, setChosen] = useState<Set<string>>(new Set());
  const pages = parts.filter((p) => chosen.has(p.id)).reduce((n, p) => n + p.pages, 0);
  const toggle = (id: string) => setChosen((s) => {
    const n = new Set(s);
    if (n.has(id)) n.delete(id);
    else n.add(id);
    return n;
  });
  return (
    <Dialog open={!!job} onClose={onClose} title="Unduh sebagian dokumen">
      {job && (
        <div className="space-y-3 text-sm">
          <p className="text-xs text-muted">
            Pilih bagian yang ingin diunduh, mis. Bab 2 untuk dikirim ke pembimbing. Nomor halaman dan daftar isi tetap seperti dokumen lengkap.
          </p>
          <div className="flex gap-3 text-xs">
            <button type="button" className="text-accent underline" onClick={() => setChosen(new Set(parts.map((p) => p.id)))}>Pilih semua</button>
            <button type="button" className="text-accent underline" onClick={() => setChosen(new Set())}>Kosongkan</button>
          </div>
          <ul className="max-h-[50vh] space-y-1 overflow-y-auto rounded-md border border-border p-2" aria-label="Bagian dokumen">
            {parts.map((p) => (
              <li key={p.id}>
                <label className="flex cursor-pointer items-center gap-2 rounded px-1.5 py-1 hover:bg-subtle">
                  <input type="checkbox" checked={chosen.has(p.id)} onChange={() => toggle(p.id)} />
                  <span className="min-w-0 flex-1 truncate">{p.label}</span>
                  <span className="shrink-0 text-xs tabular-nums text-muted">{p.pages} hlm.</span>
                </label>
              </li>
            ))}
          </ul>
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs text-muted">{chosen.size ? `${chosen.size} bagian · ${pages} halaman` : "Belum ada bagian dipilih"}</span>
            {chosen.size ? (
              <a className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-white"
                href={pdfUrl(job, true, parts.filter((p) => chosen.has(p.id)).map((p) => p.id))} onClick={onClose}>
                <FileDown aria-hidden className="size-4" strokeWidth={1.75} /> Unduh bagian terpilih
              </a>
            ) : (
              <Button size="sm" variant="primary" icon={FileDown} disabled>Unduh bagian terpilih</Button>
            )}
          </div>
        </div>
      )}
    </Dialog>
  );
}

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
  const [picking, setPicking] = useState<RenderJob>();
  const [nodeGone, setNodeGone] = useState(false);
  const autoOpen = useRef<string | undefined>(undefined);   // job yang baru diminta → buka otomatis saat selesai
  const [elapsed, setElapsed] = useState(0);

  // Pantau job yang belum selesai. Bergantung hanya pada id & status job (bukan objek/render lain): penghitung
  // detik me-render panel setiap detik, dan dulu itu me-reset jadwal pengecekan sehingga status tak pernah diperbarui.
  const reloadHistory = history.reload;   // stabil (useCallback tanpa dependensi)
  const pollId = current && ["queued", "running"].includes(current.status) ? current.id : undefined;
  useEffect(() => {
    if (!pollId) return;
    let alive = true;
    const t = setInterval(async () => {
      try {
        const j = await api<RenderJob>(`/renders/${pollId}`);
        if (!alive) return;
        setCurrent(j);
        if (!["queued", "running"].includes(j.status)) {
          clearInterval(t);
          reloadHistory();
          if (j.status === "succeeded" && j.pdf_available && autoOpen.current === j.id) {
            autoOpen.current = undefined;
            setViewing(j);
          }
        }
      } catch (e) {
        if (alive) setError(errorMessage(e));
      }
    }, 2000);
    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [pollId, reloadHistory]);

  async function render(kind: RenderJob["kind"]) {
    setBusy(true);
    setError(undefined);
    setIncomplete(undefined);
    try {
      if (!(await flush())) throw new Error("Perubahan terakhir belum tersimpan; tunggu status Tersimpan lalu coba lagi.");
      const job = await api<RenderJob>(`/documents/${documentId}/renders`, { method: "POST", body: JSON.stringify({ kind }) });
      setCurrent(job);
      setNodeGone(false);
      setElapsed(0);
      if (job.status === "succeeded" && job.pdf_available) setViewing(job);   // dari cache: langsung buka
      else autoOpen.current = job.id;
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

  // Penghitung detik selama PDF dibuat (agar pengguna tahu proses berjalan).
  useEffect(() => {
    if (!working) return;
    const t = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(t);
  }, [working]);

  return (
    <div className="space-y-4 text-sm">
      <section aria-label="Draf PDF" className="space-y-2 rounded-lg border border-accent/20 bg-accent-soft/60 p-3">
        <p className="font-medium text-accent">Draf PDF — kapan saja</p>
        <p className="text-xs text-muted">
          Bisa dibuat walau dokumen belum lengkap. Ada tulisan samar <b>DRAF</b>, dan data yang belum diisi dicetak sebagai penanda,
          mis. <span className="whitespace-nowrap">[Pembimbing 1 belum diisi]</span>. Cocok untuk dikirim ke pembimbing.
        </p>
        <Button variant="primary" size="sm" icon={FileDown} disabled={busy || working} onClick={() => render("draft")}>Unduh draf PDF</Button>
      </section>
      <section aria-label="PDF final" className="space-y-2">
        <p className="font-medium">PDF final — untuk dikumpulkan</p>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" disabled={busy || working} onClick={() => render("preview")}>Buat preview PDF</Button>
          <Button size="sm" disabled={busy || working} onClick={() => render("export")}>Ekspor PDF</Button>
        </div>
        <p className="text-xs text-muted">
          Hanya bisa jika dokumen sudah lengkap. Preview dan draf disimpan 24 jam; ekspor disimpan permanen.
        </p>
      </section>
      <ErrorBox>{error}</ErrorBox>
      {incomplete && (
        <div className="space-y-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-900">
          <p className="font-medium">Dokumen belum lengkap untuk PDF final.</p>
          <p className="text-xs">Butuh PDF sekarang? Gunakan <b>Unduh draf PDF</b> di atas.</p>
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
            <span>{KIND_LABEL[current.kind]} · revisi #{current.revision_no}</span>
            <Badge tone={STATUS[current.status].tone}>{STATUS[current.status].label}</Badge>
          </div>
          {working && (
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 text-muted">
                <Spinner />
                <span>{elapsed < 4 ? "Menyiapkan dokumen…" : elapsed < 12 ? "Menyusun halaman…" : elapsed < 22 ? "Menyusun daftar isi & daftar pustaka…" : "Hampir selesai…"}</span>
                <span className="ml-auto tabular-nums text-xs">{elapsed} dtk</span>
              </div>
              <div className="h-1 overflow-hidden rounded-full bg-subtle"><div className="h-full rounded-full bg-accent transition-[width] duration-1000" style={{ width: `${Math.min(95, elapsed * 3.5)}%` }} /></div>
              <p className="text-xs text-muted">Pertama kali ±30 detik; berikutnya biasanya ±10 detik. PDF terbuka otomatis saat selesai.</p>
            </div>
          )}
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
          {current.status === "succeeded" && (
            current.warnings?.length ? (
              <div className="space-y-1.5 rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-amber-900">
                <p className="font-medium">{current.warnings.length} bagian teks melewati margin</p>
                <p className="text-xs">Biasanya karena kata/alamat web yang sangat panjang atau isian yang terlalu panjang. Perbaiki agar sesuai aturan template.</p>
                <ul className="space-y-1 text-xs">
                  {current.warnings.map((w, i) => (
                    <li key={i} className="flex items-center justify-between gap-2">
                      <span>{w.page_key ? `Halaman otomatis (${w.page_key.replace(/_/g, " ")}) — periksa Data dokumen` : `Lebih ${w.width_pt} pt dari margin`}</span>
                      {!w.page_key && (w.node_id || w.section_id) && (
                        <button type="button" className="shrink-0 font-medium underline" onClick={() => onGoTo({ node_id: w.node_id, section_id: w.section_id })}>Tunjukkan</button>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="flex items-center gap-1.5 text-xs text-teal"><Check aria-hidden className="size-3.5" strokeWidth={1.75} /> Semua teks di dalam batas kertas</p>
            )
          )}
          {current.status === "succeeded" && current.pdf_available && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-muted">{current.page_count} halaman</span>
              <Button size="sm" variant="primary" onClick={() => setViewing(current)}>Buka PDF</Button>
              <a className="text-accent underline" href={pdfUrl(current, true)}>Unduh semua</a>
              {!!current.parts?.length && (
                <button type="button" className="text-accent underline" onClick={() => setPicking(current)}>Unduh sebagian…</button>
              )}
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
                  <span>{j.kind === "draft" ? "Draf" : j.kind === "export" || j.expires_at === null ? "Ekspor" : "Preview"} #{j.revision_no}</span>{" "}
                  <Badge tone={STATUS[j.status].tone}>{STATUS[j.status].label}</Badge>
                  <span className="block text-xs text-muted">{formatDate(j.requested_at, true)}{j.page_count ? ` · ${j.page_count} hlm.` : ""}</span>
                </span>
                {j.pdf_available && (
                  <span className="flex gap-2 text-xs">
                    <button type="button" className="text-accent underline" onClick={() => setViewing(j)}>Buka</button>
                    <a className="text-accent underline" href={pdfUrl(j, true)}>Unduh</a>
                    {!!j.parts?.length && (
                      <button type="button" className="text-accent underline" onClick={() => setPicking(j)}>Sebagian</button>
                    )}
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>

      <PartsDialog key={picking?.id ?? "none"} job={picking} onClose={() => setPicking(undefined)} />

      <Dialog open={!!viewing} onClose={() => setViewing(undefined)} title={`PDF · revisi #${viewing?.revision_no ?? ""}`} full>
        {viewing && <iframe title="Preview PDF" src={pdfUrl(viewing)} className="h-[80vh] w-full rounded border border-border" />}
      </Dialog>
    </div>
  );
}
