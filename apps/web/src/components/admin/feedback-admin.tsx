"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { formatDate, type Tone } from "@/lib/format";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Empty, ErrorBox, inputClass, Loading, Tabs } from "../ui";
import { ScopeSelect, scopeQuery, useInsightScopes } from "./scope-select";

type Status = "new" | "in_progress" | "resolved" | "dismissed";
type FeedbackItem = {
  id: string; category: "bug" | "suggestion" | "question"; status: Status; message: string; page_path: string | null;
  context: { user_agent?: string; render_job?: { id: string; status: string; error_code: string | null; error_node_id: string | null } };
  admin_note: string | null; created_at: string; updated_at: string; user_email: string | null; user_name: string | null;
  user_study_program: string | null;
  document_id: string | null; document_title: string | null; handled_by_name: string | null;
};

const CATEGORY: Record<FeedbackItem["category"], { label: string; tone: Tone }> = {
  bug: { label: "Tidak berfungsi", tone: "red" },
  suggestion: { label: "Saran", tone: "blue" },
  question: { label: "Pertanyaan", tone: "purple" },
};
const STATUS: Record<Status, { label: string; tone: Tone }> = {
  new: { label: "Baru", tone: "amber" },
  in_progress: { label: "Diproses", tone: "blue" },
  resolved: { label: "Selesai", tone: "green" },
  dismissed: { label: "Diabaikan", tone: "gray" },
};

export function FeedbackAdmin() {
  const scopes = useInsightScopes();
  const [scopeKey, setScopeKey] = useState<string>();
  const scope = scopes.options.find((o) => o.key === scopeKey) ?? scopes.options[0];
  const [filter, setFilter] = useState<Status | "all">("new");
  const list = useApi<FeedbackItem[]>(scope ? `/admin/feedback?limit=200&${scopeQuery(scope)}${filter === "all" ? "" : `&status=${filter}`}` : null);
  if (!scopes.loading && !scope) return <ErrorBox>Anda tidak memiliki akses ke Umpan balik.</ErrorBox>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-[1.75rem] font-semibold leading-tight">Umpan balik</h1>
        <p className="mt-1 text-sm text-muted">Laporan dari pengguna lewat tombol Umpan balik. Isi dokumen tidak ikut terkirim; hanya judul dan status PDF terakhir.</p>
      </div>
      <ScopeSelect options={scopes.options} value={scope?.key ?? ""} onChange={setScopeKey} />
      <Tabs<Status | "all"> value={filter} onChange={setFilter}
        tabs={[...(Object.keys(STATUS) as Status[]).map((k) => ({ id: k, label: STATUS[k].label })), { id: "all" as const, label: "Semua" }]} />
      <ErrorBox>{list.error && errorMessage(list.error)}</ErrorBox>
      {list.loading && !list.data ? (
        <Loading />
      ) : !list.data?.length ? (
        <Empty>Tidak ada umpan balik{filter === "all" ? "" : ` berstatus "${STATUS[filter].label}"`}.</Empty>
      ) : (
        <ul className="space-y-3">
          {list.data.map((f) => <FeedbackCard key={`${f.id}-${f.updated_at}`} item={f} onChanged={list.reload} />)}
        </ul>
      )}
    </div>
  );
}

function FeedbackCard({ item, onChanged }: { item: FeedbackItem; onChanged: () => void }) {
  const [note, setNote] = useState(item.admin_note ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const job = item.context.render_job;

  async function setStatus(status: Status) {
    setBusy(true);
    setError(undefined);
    try {
      await api(`/admin/feedback/${item.id}`, { method: "PATCH", body: JSON.stringify({ status, admin_note: note.trim() || null }) });
      onChanged();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="space-y-3 rounded-lg border border-border bg-surface p-4" aria-label={`Umpan balik dari ${item.user_name ?? "pengguna"}`}>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Badge tone={CATEGORY[item.category].tone}>{CATEGORY[item.category].label}</Badge>
        <Badge tone={STATUS[item.status].tone}>{STATUS[item.status].label}</Badge>
        <span className="font-medium">{item.user_name ?? "(pengguna dihapus)"}</span>
        {item.user_email && <span className="text-muted">{item.user_email}</span>}
        <span className="text-xs text-muted">· {item.user_study_program ?? "prodi belum diisi"}</span>
        <span className="ml-auto text-xs text-muted">{formatDate(item.created_at, true)}</span>
      </div>
      <p className="whitespace-pre-wrap text-sm">{item.message}</p>
      <dl className="grid gap-x-6 gap-y-0.5 text-xs text-muted sm:grid-cols-2">
        {item.page_path && <div><dt className="inline">Halaman: </dt><dd className="inline font-mono">{item.page_path}</dd></div>}
        {item.document_title && <div><dt className="inline">Dokumen: </dt><dd className="inline">{item.document_title}</dd></div>}
        {job && <div><dt className="inline">PDF terakhir: </dt><dd className="inline">{job.status}{job.error_code ? ` · ${job.error_code}` : ""}{job.error_node_id ? ` · node ${job.error_node_id}` : ""}</dd></div>}
        {item.context.user_agent && <div className="truncate" title={item.context.user_agent}><dt className="inline">Peramban: </dt><dd className="inline">{item.context.user_agent}</dd></div>}
        {item.handled_by_name && <div><dt className="inline">Ditangani: </dt><dd className="inline">{item.handled_by_name}, {formatDate(item.updated_at, true)}</dd></div>}
      </dl>
      <div className="flex flex-wrap items-center gap-2">
        <input aria-label="Catatan admin" className={`${inputClass} max-w-md`} placeholder="Catatan internal (opsional)" maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} />
        {item.status !== "in_progress" && <Button size="sm" disabled={busy} onClick={() => setStatus("in_progress")}>Proses</Button>}
        {item.status !== "resolved" && <Button size="sm" variant="primary" disabled={busy} onClick={() => setStatus("resolved")}>Tandai selesai</Button>}
        {item.status !== "dismissed" && <Button size="sm" variant="ghost" disabled={busy} onClick={() => setStatus("dismissed")}>Abaikan</Button>}
        {(item.status === "resolved" || item.status === "dismissed") && <Button size="sm" variant="ghost" disabled={busy} onClick={() => setStatus("new")}>Buka lagi</Button>}
      </div>
      <ErrorBox>{error}</ErrorBox>
    </li>
  );
}
