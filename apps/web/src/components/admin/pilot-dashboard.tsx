"use client";

import Link from "next/link";
import { useState } from "react";
import { formatDate } from "@/lib/format";
import { errorMessage, useApi } from "@/lib/use-api";
import { Card, ErrorBox, Loading, Tabs } from "../ui";
import { ScopeSelect, scopeQuery, useInsightScopes } from "./scope-select";

export type PilotStats = {
  period_days: number;
  generated_at: string;
  users: { total: number; new: number; active: number };
  documents: { total: number; new: number; active: number };
  renders: {
    total: number; succeeded: number; failed: number; pending: number; failure_rate: number | null;
    avg_duration_s: number | null; p95_duration_s: number | null; cache_hits: number; by_error_code: { code: string; count: number }[];
  };
  feedback: { open: number; new: number; by_category: Record<string, number> };
  scope: { scope_type: string; scope_id: string | null; label: string };
  daily: { date: string; renders: number; failed: number; new_users: number; active_documents: number }[];
};

// Kode error render (uskrender/rendering service) → arti untuk admin.
const ERROR_LABEL: Record<string, string> = {
  RENDER_FAILED: "Compile LaTeX gagal", CONTENT_INVALID: "Isi tidak lolos generator", REFERENCE_INVALID: "Referensi tidak lengkap",
  IMAGE_INVALID: "Gambar tidak dapat diproses", DOCUMENT_TOO_LARGE: "Dokumen terlalu besar", RENDER_TIMEOUT: "Melebihi batas waktu", RESOURCE_LIMIT: "Melebihi batas memori/CPU",
  BIBLIOGRAPHY_FAILED: "Daftar pustaka (Biber) gagal", INTERNAL: "Kesalahan server render", UNKNOWN: "Tidak diketahui",
};

const nf = new Intl.NumberFormat("id-ID");
const pct = (x: number | null) => (x === null ? "—" : `${new Intl.NumberFormat("id-ID", { maximumFractionDigits: 1 }).format(x * 100)}%`);
const sec = (x: number | null) => (x === null ? "—" : `${new Intl.NumberFormat("id-ID", { maximumFractionDigits: 1 }).format(x)} dtk`);
const shortDay = new Intl.DateTimeFormat("id-ID", { day: "numeric", month: "short", timeZone: "UTC" });

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-lg border border-border bg-surface px-4 py-3">
      <p className="text-xs font-medium uppercase tracking-wide text-muted">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>
      {sub && <p className="mt-0.5 text-xs text-muted">{sub}</p>}
    </div>
  );
}

/** Render per hari: satu seri (judul menamainya, tanpa legenda); jumlah gagal ada di tooltip & tabel. */
function DailyRenders({ daily }: { daily: PilotStats["daily"] }) {
  const [hover, setHover] = useState<number>();
  const max = Math.max(1, ...daily.map((d) => d.renders));
  const h = 140;
  const d = hover !== undefined ? daily[hover] : undefined;
  return (
    <div>
      <div className="relative" onMouseLeave={() => setHover(undefined)}>
        <div className="flex items-end gap-[2px] border-b border-border" style={{ height: h }} role="img"
          aria-label={`Render per hari, maksimum ${max}. Rincian ada di tabel di bawah.`}>
          {daily.map((x, i) => (
            <div key={x.date} className="flex h-full flex-1 cursor-default items-end" onMouseEnter={() => setHover(i)} onFocus={() => setHover(i)} tabIndex={-1}>
              <div className={`w-full max-w-6 mx-auto rounded-t-[4px] ${hover === i ? "bg-accent" : "bg-accent/70"}`}
                style={{ height: x.renders ? Math.max(2, (x.renders / max) * (h - 8)) : 0 }} />
            </div>
          ))}
        </div>
        {d && (
          <div className="pointer-events-none absolute -top-2 z-10 -translate-x-1/2 -translate-y-full rounded-md border border-border bg-surface px-2.5 py-1.5 text-xs shadow"
            style={{ left: `${((hover! + 0.5) / daily.length) * 100}%` }}>
            <p className="font-medium">{shortDay.format(new Date(d.date))}</p>
            <p className="tabular-nums">{nf.format(d.renders)} render · {nf.format(d.failed)} gagal</p>
          </div>
        )}
      </div>
      <div className="mt-1 flex justify-between text-xs text-muted">
        <span>{daily[0] && shortDay.format(new Date(daily[0].date))}</span>
        <span>{daily.at(-1) && shortDay.format(new Date(daily.at(-1)!.date))}</span>
      </div>
    </div>
  );
}

export function PilotDashboard() {
  const scopes = useInsightScopes();
  const [days, setDays] = useState<"7" | "30" | "90">("7");
  const [scopeKey, setScopeKey] = useState<string>();
  const scope = scopes.options.find((o) => o.key === scopeKey) ?? scopes.options[0];
  const s = useApi<PilotStats>(scope ? `/admin/stats?days=${days}&${scopeQuery(scope)}` : null);
  if (!scopes.loading && !scope) return <ErrorBox>Anda tidak memiliki akses ke Dasbor pilot.</ErrorBox>;
  const st = s.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-[1.75rem] font-semibold leading-tight">Dasbor pilot</h1>
          <p className="mt-1 text-sm text-muted">Angka agregat penggunaan dan kesehatan render. Tidak memuat isi dokumen.</p>
        </div>
        <ScopeSelect options={scopes.options} value={scope?.key ?? ""} onChange={setScopeKey} />
        <Tabs<"7" | "30" | "90"> value={days} onChange={setDays} tabs={[{ id: "7", label: "7 hari" }, { id: "30", label: "30 hari" }, { id: "90", label: "90 hari" }]} />
      </div>
      <ErrorBox>{s.error && errorMessage(s.error)}</ErrorBox>
      {!st ? (
        <Loading />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Pengguna aktif" value={nf.format(st.users.active)} sub={`${nf.format(st.users.new)} baru · ${nf.format(st.users.total)} total`} />
            <Stat label="Dokumen aktif" value={nf.format(st.documents.active)} sub={`${nf.format(st.documents.new)} baru · ${nf.format(st.documents.total)} total`} />
            <Stat label="Render gagal" value={pct(st.renders.failure_rate)} sub={`${nf.format(st.renders.failed)} dari ${nf.format(st.renders.total)} render`} />
            <Stat label="Umpan balik terbuka" value={nf.format(st.feedback.open)} sub={`${nf.format(st.feedback.new)} masuk dalam periode`} />
          </div>

          <Card title="Render per hari">
            <DailyRenders daily={st.daily} />
            <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-1 text-sm sm:grid-cols-4">
              <div><dt className="text-muted">Rata-rata durasi</dt><dd className="tabular-nums">{sec(st.renders.avg_duration_s)}</dd></div>
              <div><dt className="text-muted">p95 durasi</dt><dd className="tabular-nums">{sec(st.renders.p95_duration_s)}</dd></div>
              <div><dt className="text-muted">Dari cache</dt><dd className="tabular-nums">{nf.format(st.renders.cache_hits)}</dd></div>
              <div><dt className="text-muted">Sedang antre</dt><dd className="tabular-nums">{nf.format(st.renders.pending)}</dd></div>
            </dl>
          </Card>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card title="Penyebab render gagal">
              {!st.renders.by_error_code.length ? (
                <p className="text-sm text-muted">Tidak ada render gagal dalam periode ini.</p>
              ) : (
                <table className="data-table w-full text-sm">
                  <tbody className="divide-y divide-border">
                    {st.renders.by_error_code.map((e) => (
                      <tr key={e.code}>
                        <td className="py-1.5">{ERROR_LABEL[e.code] ?? e.code} <span className="text-xs text-muted">{e.code}</span></td>
                        <td className="py-1.5 text-right tabular-nums">{nf.format(e.count)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </Card>
            <Card title="Umpan balik" actions={<Link href="/admin/feedback" className="text-sm text-accent underline">Buka daftar</Link>}>
              <table className="data-table w-full text-sm">
                <tbody className="divide-y divide-border">
                  {[["bug", "Tidak berfungsi"], ["suggestion", "Saran"], ["question", "Pertanyaan"]].map(([k, label]) => (
                    <tr key={k}><td className="py-1.5">{label}</td><td className="py-1.5 text-right tabular-nums">{nf.format(st.feedback.by_category[k] ?? 0)}</td></tr>
                  ))}
                </tbody>
              </table>
            </Card>
          </div>

          <Card title="Rincian harian">
            <div className="max-h-80 overflow-y-auto">
              <table className="data-table w-full text-sm">
                <thead className="sticky top-0 bg-surface text-left text-xs uppercase tracking-wide text-muted">
                  <tr><th className="py-1.5">Tanggal</th><th className="py-1.5 text-right">Render</th><th className="py-1.5 text-right">Gagal</th><th className="py-1.5 text-right">Pengguna baru</th><th className="py-1.5 text-right">Dokumen aktif</th></tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {[...st.daily].reverse().map((d) => (
                    <tr key={d.date} className="tabular-nums">
                      <td className="py-1">{shortDay.format(new Date(d.date))}</td>
                      <td className="py-1 text-right">{d.renders}</td><td className="py-1 text-right">{d.failed}</td>
                      <td className="py-1 text-right">{d.new_users}</td><td className="py-1 text-right">{d.active_documents}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
          <p className="text-xs text-muted">{st.scope.label} · diperbarui {formatDate(st.generated_at, true)} · tanggal dalam WIB.</p>
        </>
      )}
    </div>
  );
}
