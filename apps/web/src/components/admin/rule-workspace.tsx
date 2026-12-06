"use client";

import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { formatValue, RULE_STATUS } from "@/lib/format";
import type { GuidelineRule, GuidelineSource, QuoteCheck, RuleHelp, RuleValue, SourceKind, WordSuggestion } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Empty, ErrorBox, Field, inputBase, inputClass, Loading, Notice } from "../ui";
import { useAdmin } from "./admin-context";
import { RuleValueInput } from "./rule-value-input";

export const KIND_LABEL: Record<SourceKind, string> = {
  guideline_pdf: "Panduan/peraturan (PDF)",
  template_pdf: "Contoh template (PDF)",
  template_docx: "Template Word (.docx)",
};

export const QUOTE: Record<QuoteCheck, { label: string; tone: "green" | "blue" | "red" | "amber" | "purple" }> = {
  verified: { label: "Kutipan ditemukan", tone: "green" },
  page_corrected: { label: "Ditemukan di halaman lain", tone: "blue" },
  not_found: { label: "Kutipan tidak ditemukan", tone: "red" },
  unverifiable: { label: "Halaman scan — periksa manual", tone: "amber" },
  document_style: { label: "Dari pengaturan Word", tone: "purple" },
};

const RANK: Record<string, number> = { approved: 3, verified: 2, extracted: 1, unknown: 0 };

/** Aturan yang berlaku per kunci (status tertinggi, lalu terbaru) — sama dengan penautan template di server. */
export function currentRules(rules: GuidelineRule[] | undefined): Map<string, GuidelineRule> {
  const out = new Map<string, GuidelineRule>();
  for (const r of rules ?? []) {
    if (r.status === "deprecated") continue;
    const cur = out.get(r.rule_key);
    if (!cur || (RANK[r.status] ?? 0) >= (RANK[cur.status] ?? 0)) out.set(r.rule_key, r);
  }
  return out;
}

// --- berkas sumber --------------------------------------------------------------------------------

type LinkResult = {
  checked: number;
  counts: Record<"verified" | "page_corrected" | "not_found" | "unverifiable", number>;
  corrected: { code: string; rule_key: string; from: number | null; to: number }[];
  not_found: { code: string; rule_key: string; page: number | null }[];
};

export function SourcesPanel({ guidelineId, sources, reload, onRulesChanged, canEdit }: { guidelineId: string; sources: GuidelineSource[] | undefined; reload: () => void; onRulesChanged?: () => void; canEdit: boolean }) {
  const [kind, setKind] = useState<SourceKind>("guideline_pdf");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [linking, setLinking] = useState<string>();
  const [linked, setLinked] = useState<{ file: string; result: LinkResult }>();

  async function linkRules(s: GuidelineSource) {
    setLinking(s.id);
    setError(undefined);
    try {
      const result = await api<LinkResult>(`/admin/guideline-sources/${s.id}/link-rules`, { method: "POST" });
      setLinked({ file: s.filename ?? "berkas", result });
      onRulesChanged?.();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLinking(undefined);
    }
  }

  async function upload(file: File) {
    setBusy(true);
    setError(undefined);
    try {
      const form = new FormData();
      form.set("kind", kind);
      form.set("file", file);
      await api(`/admin/guidelines/${guidelineId}/sources`, { method: "POST", body: form });
      reload();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function remove(s: GuidelineSource) {
    if (!confirm(`Hapus berkas "${s.filename}"?`)) return;
    setError(undefined);
    try {
      await api(`/admin/guideline-sources/${s.id}`, { method: "DELETE" });
      reload();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <section aria-label="Berkas peraturan" className="space-y-3 rounded-lg border border-border bg-surface p-4">
      <div>
        <h2 className="font-semibold">Berkas peraturan resmi</h2>
        <p className="text-sm text-muted">Dasar setiap aturan. Unggah panduan penulisan (PDF, termasuk hasil scan), contoh template, atau template Word dari prodi/fakultas/universitas.</p>
      </div>
      {!sources ? (
        <Loading />
      ) : !sources.length ? (
        <Empty>Belum ada berkas. Unggah peraturan resmi terlebih dahulu.</Empty>
      ) : (
        <ul className="divide-y divide-border rounded-md border border-border text-sm">
          {sources.map((s) => (
            <li key={s.id} className="flex flex-wrap items-center gap-2 px-3 py-2">
              <Badge tone={s.kind === "template_docx" ? "purple" : s.kind === "template_pdf" ? "blue" : "gray"}>{KIND_LABEL[s.kind]}</Badge>
              <span className="min-w-0 flex-1 truncate">{s.filename}</span>
              {s.page_count !== null && <span className="text-xs text-muted">{s.page_count} hlm.{s.scanned_pages ? ` (${s.scanned_pages} scan)` : ""}</span>}
              <a className="text-xs text-accent underline" href={`/api/v1/admin/guideline-sources/${s.id}/file`} target="_blank" rel="noreferrer">Buka</a>
              {canEdit && s.mime_type === "application/pdf" && (
                <Button size="sm" disabled={!!linking} onClick={() => linkRules(s)}
                  title="Tautkan aturan yang belum punya berkas sumber ke PDF ini dan periksa semua kutipannya">
                  {linking === s.id ? "Memeriksa…" : "Periksa semua kutipan"}
                </Button>
              )}
              {canEdit && <button type="button" className="text-xs text-muted hover:text-danger" onClick={() => remove(s)}>Hapus</button>}
            </li>
          ))}
        </ul>
      )}
      {canEdit && (
        <div className="flex flex-wrap items-end gap-2">
          <Field label="Jenis berkas">
            <select className={`${inputBase} py-1.5`} value={kind} onChange={(e) => setKind(e.target.value as SourceKind)}>
              {(Object.keys(KIND_LABEL) as SourceKind[]).map((k) => <option key={k} value={k}>{KIND_LABEL[k]}</option>)}
            </select>
          </Field>
          <label className={`cursor-pointer rounded-md border border-border px-3 py-1.5 text-sm hover:bg-background ${busy ? "opacity-50" : ""}`}>
            {busy ? "Mengunggah…" : "Pilih berkas…"}
            <input aria-label="Unggah berkas peraturan" type="file" className="sr-only" disabled={busy}
              accept={kind === "template_docx" ? ".docx" : "application/pdf"}
              onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) void upload(f); }} />
          </label>
        </div>
      )}
      {linked && (
        <div role="status" className="space-y-2 rounded-md border border-border bg-background p-3 text-sm">
          {linked.result.checked === 0 ? (
            <p>Semua aturan yang berkutipan sudah tertaut ke berkas sumber.</p>
          ) : (
            <>
              <p className="font-medium">{linked.result.checked} aturan ditautkan ke {linked.file}:</p>
              <ul className="space-y-0.5">
                <li><Badge tone="green">{linked.result.counts.verified}</Badge> kutipan ditemukan di halaman yang tercatat</li>
                <li><Badge tone="blue">{linked.result.counts.page_corrected}</Badge> kutipan ditemukan; nomor halaman disesuaikan ke halaman PDF (mis. halaman tercetak → halaman berkas)</li>
                <li><Badge tone="red">{linked.result.counts.not_found}</Badge> kutipan tidak ditemukan — periksa dan perbaiki</li>
                {linked.result.counts.unverifiable > 0 && <li><Badge tone="amber">{linked.result.counts.unverifiable}</Badge> di halaman hasil scan — cocokkan manual</li>}
              </ul>
              {linked.result.not_found.length > 0 && (
                <p className="text-xs text-muted">Tidak ditemukan: {linked.result.not_found.map((n) => n.rule_key).join(", ")}. Buka di lembar kerja di bawah (filter dengan pencarian) untuk memperbaiki kutipannya.</p>
              )}
            </>
          )}
        </div>
      )}
      <ErrorBox>{error}</ErrorBox>
    </section>
  );
}

// --- lembar kerja aturan --------------------------------------------------------------------------

type Draft = { value: RuleValue; sourceFileId: string; page: string; quote: string; note: string };

export function RuleWorkspace({
  guidelineId,
  rules,
  reloadRules,
  sources,
  canEdit,
}: {
  guidelineId: string;
  rules: GuidelineRule[] | undefined;
  reloadRules: () => void;
  sources: GuidelineSource[] | undefined;
  canEdit: boolean;
}) {
  const { registry } = useAdmin();
  const help = useApi<RuleHelp>("/admin/rule-help");
  const current = useMemo(() => currentRules(rules), [rules]);
  const [key, setKey] = useState<string>();
  const [viewSourceId, setViewSourceId] = useState<string>();
  const [viewPage, setViewPage] = useState(1);
  const [q, setQ] = useState("");
  const [onlyMissing, setOnlyMissing] = useState(false);

  const pdfSources = (sources ?? []).filter((s) => s.mime_type === "application/pdf");
  const defaultSource = pdfSources.find((s) => s.kind === "guideline_pdf") ?? pdfSources[0];
  const viewSource = (sources ?? []).find((s) => s.id === viewSourceId) ?? defaultSource ?? sources?.[0];

  if (!help.data || !registry) return <Loading />;
  const needle = q.trim().toLowerCase();
  const filled = help.data.groups.flatMap((g) => g.keys).filter((k) => current.get(k)?.candidate_value != null).length;
  const total = Object.keys(help.data.descriptions).length;

  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <input className={`${inputBase} w-56 py-1.5`} placeholder="Cari aturan…" value={q} onChange={(e) => setQ(e.target.value)} />
          <label className="flex items-center gap-1 text-sm">
            <input type="checkbox" checked={onlyMissing} onChange={(e) => setOnlyMissing(e.target.checked)} /> Belum diisi saja
          </label>
          <span className="ml-auto text-sm text-muted">{filled}/{total} terisi</span>
        </div>
        {!pdfSources.length && <Notice>Unggah PDF peraturan di atas agar kutipan dapat diperiksa dan ditampilkan berdampingan.</Notice>}
        <div className="max-h-[75vh] space-y-4 overflow-y-auto pr-1">
          {help.data.groups.map((g) => {
            const keys = g.keys.filter((k) => {
              const r = current.get(k);
              if (onlyMissing && r?.candidate_value != null) return false;
              return !needle || k.includes(needle) || (help.data!.descriptions[k] ?? "").toLowerCase().includes(needle);
            });
            if (!keys.length) return null;
            return (
              <section key={g.id} aria-label={g.label}>
                <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">{g.label}</h3>
                <ul className="divide-y divide-border rounded-md border border-border bg-surface">
                  {keys.map((k) => {
                    const r = current.get(k);
                    const spec = registry.rules[k];
                    const open = key === k;
                    return (
                      <li key={k}>
                        <button type="button" aria-expanded={open} onClick={() => setKey(open ? undefined : k)}
                          className={`flex w-full items-start gap-2 px-3 py-2 text-left text-sm ${open ? "bg-accent/5" : "hover:bg-background"}`}>
                          <span className="min-w-0 flex-1">
                            <span className="block">{help.data!.descriptions[k] || k}</span>
                            <span className="font-mono text-xs text-muted">{k}{spec?.required ? " · wajib" : ""}</span>
                          </span>
                          <span className="flex shrink-0 flex-col items-end gap-1">
                            <span className={r?.candidate_value != null ? "font-medium" : "text-muted"}>
                              {r?.candidate_value != null ? formatValue(r.candidate_value, spec) : "—"}
                            </span>
                            <span className="flex gap-1">
                              {r && <Badge tone={RULE_STATUS[r.status].tone}>{RULE_STATUS[r.status].label}</Badge>}
                              {r?.quote_check && <Badge tone={QUOTE[r.quote_check].tone}>{QUOTE[r.quote_check].label}</Badge>}
                            </span>
                          </span>
                        </button>
                        {open && (
                          <RuleEditor
                            key={k}
                            guidelineId={guidelineId}
                            ruleKey={k}
                            rule={r}
                            pdfSources={pdfSources}
                            allSources={sources ?? []}
                            defaultSourceId={defaultSource?.file_id}
                            canEdit={canEdit}
                            onPage={(fileId, page) => {
                              const src = (sources ?? []).find((s) => s.file_id === fileId);
                              if (src) setViewSourceId(src.id);
                              if (page) setViewPage(page);
                            }}
                            onSaved={reloadRules}
                          />
                        )}
                      </li>
                    );
                  })}
                </ul>
              </section>
            );
          })}
        </div>
      </div>

      <div className="space-y-2 lg:sticky lg:top-[4.5rem] lg:self-start">
        {sources?.length ? (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <select aria-label="Berkas yang ditampilkan" className={`${inputBase} max-w-full py-1.5`} value={viewSource?.id ?? ""}
                onChange={(e) => { setViewSourceId(e.target.value); setViewPage(1); }}>
                {sources.map((s) => <option key={s.id} value={s.id}>{s.filename} — {KIND_LABEL[s.kind]}</option>)}
              </select>
              {viewSource?.mime_type === "application/pdf" && (
                <label className="flex items-center gap-1 text-sm">
                  Hlm.
                  <input aria-label="Halaman PDF" type="number" min={1} max={viewSource.page_count ?? undefined} className={`${inputBase} w-20 py-1.5`}
                    value={viewPage} onChange={(e) => setViewPage(Math.max(1, Number(e.target.value) || 1))} />
                </label>
              )}
            </div>
            {viewSource?.mime_type === "application/pdf" ? (
              <iframe
                key={`${viewSource.id}-${viewPage}`}
                title="Berkas peraturan"
                src={`/api/v1/admin/guideline-sources/${viewSource.id}/file#page=${viewPage}`}
                className="h-[calc(100vh-8.5rem)] min-h-[28rem] w-full rounded-lg border border-border bg-white shadow-card"
              />
            ) : viewSource ? (
              <WordSuggestions guidelineId={guidelineId} source={viewSource} current={current} canEdit={canEdit} onApplied={reloadRules} />
            ) : null}
          </>
        ) : (
          <Empty>Berkas peraturan akan tampil di sini.</Empty>
        )}
      </div>
    </div>
  );
}

function RuleEditor({
  guidelineId,
  ruleKey,
  rule,
  pdfSources,
  allSources,
  defaultSourceId,
  canEdit,
  onPage,
  onSaved,
}: {
  guidelineId: string;
  ruleKey: string;
  rule: GuidelineRule | undefined;
  pdfSources: GuidelineSource[];
  allSources: GuidelineSource[];
  defaultSourceId: string | undefined;
  canEdit: boolean;
  onPage: (fileId: string, page: number | null) => void;
  onSaved: () => void;
}) {
  const { registry } = useAdmin();
  const spec = registry!.rules[ruleKey];
  const [d, setD] = useState<Draft>({
    value: rule?.candidate_value ?? null,
    sourceFileId: rule?.source_file_id ?? defaultSourceId ?? "",
    page: rule?.source_page?.toString() ?? "",
    quote: rule?.source_quote ?? "",
    note: rule?.note ?? "",
  });
  const [check, setCheck] = useState<{ status: QuoteCheck | null; page: number | null }>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [saved, setSaved] = useState<string>();
  const isPdf = pdfSources.some((s) => s.file_id === d.sourceFileId);
  const reviewed = rule && (rule.status === "verified" || rule.status === "approved");

  // Tampilkan halaman yang sedang diisi di panel kanan.
  useEffect(() => {
    if (d.sourceFileId) onPage(d.sourceFileId, d.page ? Number(d.page) : null);
  }, [d.sourceFileId, d.page]); // eslint-disable-line react-hooks/exhaustive-deps -- onPage stabil secara fungsional

  // Periksa kutipan sambil mengetik (tanpa AI: dicocokkan dengan teks PDF).
  useEffect(() => {
    if (!isPdf || d.quote.trim().length < 8) {
      setCheck(undefined); // eslint-disable-line react-hooks/set-state-in-effect -- reset saat input tidak dapat diperiksa
      return;
    }
    const t = setTimeout(() => {
      api<{ status: QuoteCheck | null; page: number | null }>(`/admin/guidelines/${guidelineId}/check-quote`, {
        method: "POST",
        body: JSON.stringify({ source_file_id: d.sourceFileId, page: d.page ? Number(d.page) : null, quote: d.quote }),
      }).then(setCheck).catch(() => setCheck(undefined));
    }, 600);
    return () => clearTimeout(t);
  }, [guidelineId, isPdf, d.sourceFileId, d.page, d.quote]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    setSaved(undefined);
    const body = {
      candidate_value: d.value,
      source_file_id: d.sourceFileId || null,
      source_page: d.page ? Number(d.page) : null,
      source_quote: d.quote.trim() || null,
      note: d.note.trim() || null,
    };
    try {
      const r = rule
        ? await api<GuidelineRule>(`/admin/guideline-rules/${rule.id}`, { method: "PATCH", body: JSON.stringify(body) })
        : await api<GuidelineRule>(`/admin/guidelines/${guidelineId}/rules`, { method: "POST", body: JSON.stringify({ rule_key: ruleKey, ...body }) });
      setSaved(r.quote_check === "page_corrected" ? `Tersimpan. Kutipan ditemukan di hlm. ${r.source_page}; halaman diperbaiki.` : "Tersimpan.");
      if (r.source_page) setD((cur) => ({ ...cur, page: String(r.source_page) }));  // halaman hasil koreksi server
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (!canEdit) {
    return (
      <div className="space-y-1 bg-background px-3 py-2 text-sm">
        {rule?.source_quote ? <p><q className="italic">{rule.source_quote}</q>{rule.source_page && <span className="text-muted"> — hlm. {rule.source_page}</span>}</p> : <p className="text-muted">Belum ada sumber.</p>}
        {rule?.note && <p className="text-amber-800">Catatan: {rule.note}</p>}
      </div>
    );
  }

  return (
    <form onSubmit={save} className="space-y-3 bg-background px-3 py-3" aria-label={`Ubah ${ruleKey}`}>
      {reviewed && <Notice>Sudah {RULE_STATUS[rule.status].label.toLowerCase()}. Mengubah nilai atau sumber mengembalikannya ke Diekstrak (perlu diverifikasi ulang).</Notice>}
      <Field label="Nilai menurut peraturan">
        <RuleValueInput spec={spec} registry={registry!} value={d.value} onChange={(value) => setD({ ...d, value })} />
      </Field>
      <div className="grid grid-cols-[minmax(0,1fr)_6rem] gap-2">
        <Field label="Berkas sumber">
          <select className={inputClass} value={d.sourceFileId} onChange={(e) => setD({ ...d, sourceFileId: e.target.value })}>
            <option value="">— tanpa berkas —</option>
            {allSources.map((s) => <option key={s.id} value={s.file_id}>{s.filename}</option>)}
          </select>
        </Field>
        <Field label="Halaman"><input type="number" min={1} className={inputClass} value={d.page} onChange={(e) => setD({ ...d, page: e.target.value })} /></Field>
      </div>
      <Field label="Kutipan dari peraturan" hint="salin kalimatnya persis">
        <textarea rows={2} className={inputClass} value={d.quote} onChange={(e) => setD({ ...d, quote: e.target.value })} />
      </Field>
      {check?.status && (
        <p role="status" className="text-xs">
          <Badge tone={QUOTE[check.status].tone}>{QUOTE[check.status].label}</Badge>
          {check.status === "page_corrected" && <span className="ml-1">di hlm. {check.page}. <button type="button" className="underline" onClick={() => setD({ ...d, page: String(check.page) })}>Pakai halaman ini</button></span>}
          {check.status === "not_found" && <span className="ml-1 text-muted">Periksa ejaan atau halaman.</span>}
        </p>
      )}
      <Field label="Catatan" hint="opsional, mis. alasan memilih nilai dari rentang"><input className={inputClass} value={d.note} onChange={(e) => setD({ ...d, note: e.target.value })} /></Field>
      <ErrorBox>{error}</ErrorBox>
      <div className="flex items-center justify-end gap-2">
        {saved && <span role="status" className="text-xs text-emerald-700">{saved}</span>}
        <Button type="submit" size="sm" variant="primary" disabled={busy}>{busy ? "Menyimpan…" : rule ? "Simpan perubahan" : "Simpan aturan"}</Button>
      </div>
    </form>
  );
}

function WordSuggestions({ guidelineId, source, current, canEdit, onApplied }: { guidelineId: string; source: GuidelineSource; current: Map<string, GuidelineRule>; canEdit: boolean; onApplied: () => void }) {
  const { registry } = useAdmin();
  const list = useApi<WordSuggestion[]>(`/admin/guideline-sources/${source.id}/word-suggestions`);
  const help = useApi<RuleHelp>("/admin/rule-help");
  const [error, setError] = useState<string>();
  const [busyKey, setBusyKey] = useState<string>();

  async function apply(s: WordSuggestion) {
    setBusyKey(s.rule_key);
    setError(undefined);
    const existing = current.get(s.rule_key);
    const body = { candidate_value: s.value, source_file_id: source.file_id, source_quote: s.evidence, source_page: null };
    try {
      if (existing) await api(`/admin/guideline-rules/${existing.id}`, { method: "PATCH", body: JSON.stringify(body) });
      else await api(`/admin/guidelines/${guidelineId}/rules`, { method: "POST", body: JSON.stringify({ rule_key: s.rule_key, extraction_method: "document_style", ...body }) });
      onApplied();
      list.reload();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusyKey(undefined);
    }
  }

  return (
    <div className="space-y-2 rounded-md border border-border bg-surface p-3">
      <p className="text-sm">Nilai dibaca langsung dari pengaturan dokumen Word (tanpa AI). Periksa, lalu pilih <b>Pakai</b>.</p>
      <ErrorBox>{error || (list.error && errorMessage(list.error))}</ErrorBox>
      {!list.data ? <Loading /> : !list.data.length ? <Empty>Tidak ada pengaturan yang dapat dibaca dari berkas ini.</Empty> : (
        <ul aria-label="Usulan dari template Word" className="divide-y divide-border text-sm">
          {list.data.map((s) => (
            <li key={s.rule_key} className="flex items-center gap-2 py-2">
              <span className="min-w-0 flex-1">
                <span className="block">{help.data?.descriptions[s.rule_key] || s.rule_key}</span>
                <span className="text-xs text-muted">{s.evidence}</span>
              </span>
              <span className="font-medium">{formatValue(s.value, registry?.rules[s.rule_key])}</span>
              {s.same_as_existing ? (
                <Badge tone="green">Sudah dipakai</Badge>
              ) : canEdit ? (
                <Button size="sm" disabled={busyKey === s.rule_key} onClick={() => apply(s)}>
                  {s.existing_rule_id ? "Ganti" : "Pakai"}
                </Button>
              ) : null}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
