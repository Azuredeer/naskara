"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useMemo, useState } from "react";
import { hasRole, scopeName } from "@/lib/access";
import { api } from "@/lib/api";
import { formatDate, formatValue, ISSUE_STATUS, RULE_STATUS, ruleGroup, SCOPE_LABEL } from "@/lib/format";
import type { GuidelineIssue, GuidelineRule, GuidelineSource, GuidelineSummary, RuleStatus, RuleValue } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Card, Dialog, Empty, ErrorBox, Field, inputClass, Loading, Notice, Tabs, inputBase } from "../ui";
import { PersonName, useAdmin, usePeople } from "./admin-context";
import { AuthoringSteps } from "./authoring-guide";
import { RuleValueInput } from "./rule-value-input";
import { QUOTE, RuleWorkspace, SourcesPanel } from "./rule-workspace";

type Tab = "compose" | "rules" | "issues" | "info";
type Decision = "verify" | "approve" | "reject" | "deprecate";

export function GuidelineDetail() {
  const { id } = useParams<{ id: string }>();
  const { me, org } = useAdmin();
  const g = useApi<GuidelineSummary>(`/admin/guidelines/${id}`);
  const rules = useApi<GuidelineRule[]>(`/admin/guidelines/${id}/rules`);
  const issues = useApi<GuidelineIssue[]>(`/admin/guidelines/${id}/issues`);
  const sources = useApi<GuidelineSource[]>(`/admin/guidelines/${id}/sources`);
  // ?tab=… dari panduan langkah (mis. "Buka daftar verifikasi")
  const urlTab = useSearchParams().get("tab");
  const [chosenTab, setTab] = useState<Tab | null>(() => (["compose", "rules", "issues", "info"].includes(urlTab ?? "") ? (urlTab as Tab) : null));
  // Progres penyusunan ada di ringkasan daftar pedoman (dipakai bersama halaman Pedoman/Template, tercache).
  const summaries = useApi<GuidelineSummary[]>("/admin/guidelines");
  const summary = summaries.data?.find((x) => x.id === id);
  const reloadRules = () => {
    rules.reload();
    summaries.reload();
  };

  if (g.error) return <ErrorBox>{errorMessage(g.error)}</ErrorBox>;
  if (!g.data) return <Loading />;
  const scope = { type: g.data.scope_type, id: g.data.scope_id };
  const canEdit = hasRole(me, ["template_admin"], scope, org);
  const canReview = hasRole(me, ["template_approver"], scope, org);
  // Bawaan per peran: admin menyusun aturan dari peraturan; approver memverifikasi.
  const tab: Tab = chosenTab ?? (canEdit ? "compose" : "rules");
  const counts = (rules.data ?? []).reduce<Partial<Record<RuleStatus, number>>>((acc, r) => {
    acc[r.status] = (acc[r.status] ?? 0) + 1;
    return acc;
  }, {});
  const openIssues = (issues.data ?? []).filter((i) => i.status !== "resolved").length;

  return (
    <div className="space-y-5">
      <div>
        <Link href="/admin/guidelines" className="inline-flex items-center gap-1 text-sm text-muted hover:text-foreground"><ArrowLeft aria-hidden className="size-3.5" /> Pedoman</Link>
        <p className="mt-2 font-mono text-xs text-muted">{g.data.code}</p>
        <h1 className="font-display text-[1.75rem] font-semibold leading-tight">{g.data.title}</h1>
        <p className="mt-1 text-sm text-muted">
          {SCOPE_LABEL[g.data.scope_type]}: {scopeName(g.data.scope_type, g.data.scope_id, org)} · terbit {formatDate(g.data.issued_on)}
          {g.data.page_count && <> · {g.data.page_count} hlm.</>}
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {(Object.entries(counts) as [RuleStatus, number][]).map(([s, n]) => (
            <Badge key={s} tone={RULE_STATUS[s].tone}>{RULE_STATUS[s].label} {n}</Badge>
          ))}
        </div>
      </div>
      {summary?.progress && canEdit && (
        <div className="rounded-xl border border-border bg-surface p-4 shadow-card">
          <AuthoringSteps guideline={summary} />
        </div>
      )}
      <Tabs<Tab>
        value={tab}
        onChange={setTab}
        tabs={[
          { id: "compose", label: "Susun dari peraturan" },
          { id: "rules", label: `Daftar & verifikasi (${rules.data?.length ?? "…"})` },
          { id: "issues", label: `Isu & konflik${openIssues ? ` (${openIssues})` : ""}` },
          { id: "info", label: "Info" },
        ]}
      />
      {tab === "compose" && (
        <div className="space-y-4">
          <SourcesPanel guidelineId={id} sources={sources.data} reload={sources.reload} onRulesChanged={reloadRules} canEdit={canEdit} />
          <RuleWorkspace guidelineId={id} rules={rules.data} reloadRules={reloadRules} sources={sources.data} canEdit={canEdit} />
        </div>
      )}
      {tab === "rules" && (
        <RulesTab guidelineId={id} rules={rules.data} loading={rules.loading} error={rules.error} reload={reloadRules} canEdit={canEdit} canReview={canReview} />
      )}
      {tab === "issues" && <IssuesTab guidelineId={id} issues={issues.data} reload={issues.reload} canDecide={canEdit || canReview} canAdd={canEdit || canReview} />}
      {tab === "info" && <InfoTab g={g.data} canEdit={canEdit} reload={g.reload} />}
    </div>
  );
}

// --- aturan --------------------------------------------------------------------------------------

function RulesTab({
  guidelineId,
  rules,
  loading,
  error,
  reload,
  canEdit,
  canReview,
}: {
  guidelineId: string;
  rules: GuidelineRule[] | undefined;
  loading: boolean;
  error: unknown;
  reload: () => void;
  canEdit: boolean;
  canReview: boolean;
}) {
  const { registry } = useAdmin();
  const [status, setStatus] = useState<RuleStatus | "">("");
  const [group, setGroup] = useState("");
  const [q, setQ] = useState("");
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [editing, setEditing] = useState<GuidelineRule | "new" | null>(null);
  const [rejecting, setRejecting] = useState<GuidelineRule | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string>();
  const [err, setErr] = useState<string>();
  const people = usePeople((rules ?? []).flatMap((r) => [r.verified_by, r.approved_by]));

  const groups = useMemo(() => [...new Set((rules ?? []).map((r) => ruleGroup(r.rule_key)))].sort(), [rules]);
  const shown = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return (rules ?? []).filter(
      (r) =>
        (!status || r.status === status) &&
        (!group || ruleGroup(r.rule_key) === group) &&
        (!needle || [r.rule_key, r.code, r.source_quote ?? "", r.note ?? ""].some((s) => s.toLowerCase().includes(needle))),
    );
  }, [rules, status, group, q]);
  const actionable = shown.filter((r) => r.candidate_value !== null && (r.status === "extracted" || r.status === "verified"));

  async function decide(rule: GuidelineRule, action: Decision, note?: string) {
    await api(`/admin/guideline-rules/${rule.id}/decision`, { method: "POST", body: JSON.stringify({ action, note }) });
  }

  async function run(label: string, fn: () => Promise<void>) {
    setBusy(true);
    setErr(undefined);
    setMsg(undefined);
    try {
      await fn();
      setMsg(label);
    } catch (e) {
      setErr(errorMessage(e));
    } finally {
      setBusy(false);
      reload();
    }
  }

  const pending = (rules ?? []).filter((r) => r.candidate_value !== null && (r.status === "extracted" || r.status === "verified"));
  const notFound = pending.filter((r) => r.quote_check === "not_found").length;

  // Satu permintaan, satu transaksi. Aturan yang kutipannya tidak ditemukan di PDF dilewati server.
  async function bulk(action: "verify" | "approve", all = false) {
    const targets = all
      ? pending
      : (rules ?? []).filter((r) => selected.has(r.id) && (action === "approve" ? r.status !== "approved" : r.status === "extracted"));
    if (!targets.length) return;
    const verb = action === "approve" ? "menyetujui" : "memverifikasi";
    const skip = targets.filter((r) => r.quote_check === "not_found").length;
    const lines = [
      `Anda akan ${verb} ${targets.length - skip} aturan${all ? " (semua yang belum disetujui)" : ""}.`,
      skip ? `${skip} aturan yang kutipannya tidak ditemukan di PDF dilewati; periksa satu per satu.` : "",
      "Pastikan setiap nilai sudah dicocokkan dengan halaman pedomannya. Lanjutkan?",
    ];
    if (!confirm(lines.filter(Boolean).join("\n\n"))) return;
    setBusy(true);
    setErr(undefined);
    setMsg(undefined);
    try {
      const res = await api<{ processed: number; skipped: { code: string; reason: string }[] }>(
        `/admin/guidelines/${guidelineId}/rules/decision`,
        { method: "POST", body: JSON.stringify({ action, rule_ids: all ? null : targets.map((r) => r.id) }) },
      );
      const done = action === "approve" ? "disetujui" : "diverifikasi";
      setMsg(
        `${res.processed} aturan ${done}.` +
          (res.skipped.length ? ` Dilewati: ${res.skipped.map((x) => `${x.code} (${x.reason})`).join(", ")}.` : ""),
      );
      setSelected(new Set());
    } catch (e) {
      setErr(errorMessage(e));
    } finally {
      setBusy(false);
      reload();
    }
  }

  if (error) return <ErrorBox>{errorMessage(error)}</ErrorBox>;
  if (loading && !rules) return <Loading />;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <input className={`${inputBase} w-72`} placeholder="Cari kunci, kode, kutipan…" value={q} onChange={(e) => setQ(e.target.value)} />
        <select className={inputBase} value={status} onChange={(e) => setStatus(e.target.value as RuleStatus | "")}>
          <option value="">Semua status</option>
          {(Object.keys(RULE_STATUS) as RuleStatus[]).map((s) => <option key={s} value={s}>{RULE_STATUS[s].label}</option>)}
        </select>
        <select className={inputBase} value={group} onChange={(e) => setGroup(e.target.value)}>
          <option value="">Semua kelompok</option>
          {groups.map((g) => <option key={g}>{g}</option>)}
        </select>
        <span className="text-sm text-muted">{shown.length} aturan</span>
        <div className="ml-auto flex gap-2">
          {canReview && selected.size === 0 && pending.length - notFound > 0 && (
            <Button size="sm" variant="primary" disabled={busy} onClick={() => bulk("approve", true)}>
              Setujui semua ({pending.length - notFound})
            </Button>
          )}
          {canReview && selected.size > 0 && (
            <>
              <Button size="sm" disabled={busy} onClick={() => bulk("verify")}>Verifikasi terpilih ({selected.size})</Button>
              <Button size="sm" variant="primary" disabled={busy} onClick={() => bulk("approve")}>Setujui terpilih ({selected.size})</Button>
            </>
          )}
          {canEdit && <Button size="sm" onClick={() => setEditing("new")}>Tambah aturan</Button>}
        </div>
      </div>
      {msg && <p className="text-sm text-emerald-700">{msg}</p>}
      <ErrorBox>{err}</ErrorBox>
      {!shown.length ? (
        <Empty>Tidak ada aturan yang cocok dengan filter.</Empty>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-border bg-surface shadow-card">
          <table className="data-table w-full text-sm">
            <thead className="border-b border-border bg-background text-left text-xs font-medium text-muted">
              <tr>
                {canReview && (
                  <th className="w-8 px-3 py-2">
                    <input
                      type="checkbox"
                      aria-label="Pilih semua yang dapat diproses"
                      checked={actionable.length > 0 && actionable.every((r) => selected.has(r.id))}
                      onChange={(e) => setSelected(e.target.checked ? new Set(actionable.map((r) => r.id)) : new Set())}
                    />
                  </th>
                )}
                <th className="px-3 py-2">Aturan</th>
                <th className="px-3 py-2">Nilai</th>
                <th className="px-3 py-2">Sumber</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {shown.map((r) => {
                const spec = registry?.rules[r.rule_key];
                const canAct = r.candidate_value !== null && (r.status === "extracted" || r.status === "verified");
                return (
                  <tr key={r.id} className="align-top">
                    {canReview && (
                      <td className="px-3 py-2">
                        <input
                          type="checkbox"
                          aria-label={`Pilih ${r.code}`}
                          disabled={!canAct}
                          checked={selected.has(r.id)}
                          onChange={(e) => {
                            const next = new Set(selected);
                            if (e.target.checked) next.add(r.id);
                            else next.delete(r.id);
                            setSelected(next);
                          }}
                        />
                      </td>
                    )}
                    <td className="px-3 py-2">
                      <p className="font-mono text-xs">{r.rule_key}</p>
                      <p className="text-xs text-muted">{r.code} · {ruleGroup(r.rule_key)}{spec?.required ? " · wajib" : ""}</p>
                    </td>
                    <td className="px-3 py-2 font-medium">{formatValue(r.candidate_value, spec)}</td>
                    <td className="max-w-sm px-3 py-2">
                      {r.source_page && <span className="text-xs text-muted">hlm. {r.source_page} · </span>}
                      <q className="text-xs italic">{r.source_quote ?? "—"}</q>
                      {r.quote_check && <span className="ml-1"><Badge tone={QUOTE[r.quote_check].tone}>{QUOTE[r.quote_check].label}</Badge></span>}
                      {r.note && <p className="mt-1 text-xs text-amber-800">Catatan: {r.note}</p>}
                    </td>
                    <td className="px-3 py-2">
                      <Badge tone={RULE_STATUS[r.status].tone}>{RULE_STATUS[r.status].label}</Badge>
                      {r.approved_by ? (
                        <p className="mt-1 text-xs text-muted">oleh <PersonName id={r.approved_by} people={people} />, {formatDate(r.approved_at)}</p>
                      ) : r.verified_by ? (
                        <p className="mt-1 text-xs text-muted">oleh <PersonName id={r.verified_by} people={people} />, {formatDate(r.verified_at)}</p>
                      ) : r.extraction_method === "document_style" ? (
                        <p className="mt-1 text-xs text-muted">dari template Word</p>
                      ) : r.extraction_method === "ai_assisted" ? (
                        <p className="mt-1 text-xs text-muted">diekstrak dengan bantuan AI (data awal)</p>
                      ) : null}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 text-right">
                      <div className="flex justify-end gap-1">
                        {canReview && r.status === "extracted" && r.candidate_value !== null && (
                          <Button size="sm" disabled={busy} onClick={() => run(`${r.code} diverifikasi.`, () => decide(r, "verify"))}>Verifikasi</Button>
                        )}
                        {canReview && canAct && (
                          <Button size="sm" variant="primary" disabled={busy} onClick={() => run(`${r.code} disetujui.`, () => decide(r, "approve"))}>Setujui</Button>
                        )}
                        {canReview && ["extracted", "verified", "approved"].includes(r.status) && (
                          <Button size="sm" variant="ghost" disabled={busy} onClick={() => setRejecting(r)}>Tolak</Button>
                        )}
                        {canEdit && r.status !== "deprecated" && (
                          <Button size="sm" variant="ghost" onClick={() => setEditing(r)}>Ubah</Button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {editing && (
        <RuleDialog
          guidelineId={guidelineId}
          rule={editing === "new" ? null : editing}
          onClose={() => setEditing(null)}
          onSaved={(label) => {
            setEditing(null);
            setMsg(label);
            reload();
          }}
        />
      )}
      <RejectDialog
        rule={rejecting}
        onClose={() => setRejecting(null)}
        onReject={(note) =>
          rejecting &&
          run(`${rejecting.code} ditolak dan dikembalikan ke status Diekstrak.`, async () => {
            await decide(rejecting, "reject", note);
            setRejecting(null);
          })
        }
      />
    </div>
  );
}

function RejectDialog({ rule, onClose, onReject }: { rule: GuidelineRule | null; onClose: () => void; onReject: (note: string) => void }) {
  const [note, setNote] = useState("");
  return (
    <Dialog open={!!rule} onClose={onClose} title={`Tolak ${rule?.code ?? ""}`}>
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          onReject(note);
          setNote("");
        }}
      >
        <p className="text-sm text-muted">Aturan kembali ke status Diekstrak dan perlu diperbaiki admin template.</p>
        <Field label="Alasan penolakan">
          <textarea required rows={3} className={inputClass} value={note} onChange={(e) => setNote(e.target.value)} />
        </Field>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="danger">Tolak</Button>
        </div>
      </form>
    </Dialog>
  );
}

function RuleDialog({
  guidelineId,
  rule,
  onClose,
  onSaved,
}: {
  guidelineId: string;
  rule: GuidelineRule | null;
  onClose: () => void;
  onSaved: (label: string) => void;
}) {
  const { registry } = useAdmin();
  const [key, setKey] = useState(rule?.rule_key ?? "");
  const [value, setValue] = useState<RuleValue>(rule?.candidate_value ?? null);
  const [page, setPage] = useState(rule?.source_page?.toString() ?? "");
  const [quote, setQuote] = useState(rule?.source_quote ?? "");
  const [note, setNote] = useState(rule?.note ?? "");
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const spec = key ? registry?.rules[key] : undefined;
  const reviewed = rule && (rule.status === "verified" || rule.status === "approved");

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    const common = { candidate_value: value, source_page: page ? Number(page) : null, source_quote: quote || null, note: note || null };
    try {
      if (rule) {
        await api(`/admin/guideline-rules/${rule.id}`, { method: "PATCH", body: JSON.stringify(common) });
        onSaved(`${rule.code} disimpan.`);
      } else {
        const r = await api<GuidelineRule>(`/admin/guidelines/${guidelineId}/rules`, {
          method: "POST",
          body: JSON.stringify({ rule_key: key, ...common }),
        });
        onSaved(`${r.code} ditambahkan.`);
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open onClose={onClose} title={rule ? `Ubah ${rule.code}` : "Tambah aturan"}>
      <form onSubmit={save} className="space-y-3">
        {reviewed && (
          <Notice>Aturan ini sudah {RULE_STATUS[rule.status].label.toLowerCase()}. Mengubah nilai, halaman, atau kutipan mengembalikannya ke status Diekstrak dan perlu diverifikasi ulang.</Notice>
        )}
        <Field label="Kunci aturan (rule registry)">
          {rule ? (
            <input className={inputClass} value={key} disabled />
          ) : (
            <select required className={inputClass} value={key} onChange={(e) => { setKey(e.target.value); setValue(null); }}>
              <option value="">— pilih —</option>
              {Object.keys(registry?.rules ?? {}).sort().map((k) => <option key={k} value={k}>{k}</option>)}
            </select>
          )}
        </Field>
        {spec && registry && (
          <Field label="Nilai menurut pedoman" hint={spec.type}>
            <RuleValueInput spec={spec} registry={registry} value={value} onChange={setValue} />
          </Field>
        )}
        <div className="grid grid-cols-4 gap-3">
          <Field label="Halaman"><input type="number" min={1} className={inputClass} value={page} onChange={(e) => setPage(e.target.value)} /></Field>
          <div className="col-span-3">
            <Field label="Kutipan dari pedoman"><input className={inputClass} value={quote} onChange={(e) => setQuote(e.target.value)} /></Field>
          </div>
        </div>
        <Field label="Catatan / keputusan"><textarea rows={2} className={inputClass} value={note} onChange={(e) => setNote(e.target.value)} /></Field>
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={busy || !key}>Simpan</Button>
        </div>
      </form>
    </Dialog>
  );
}

// --- isu -----------------------------------------------------------------------------------------

function IssuesTab({
  guidelineId,
  issues,
  reload,
  canDecide,
  canAdd,
}: {
  guidelineId: string;
  issues: GuidelineIssue[] | undefined;
  reload: () => void;
  canDecide: boolean;
  canAdd: boolean;
}) {
  const [deciding, setDeciding] = useState<GuidelineIssue | null>(null);
  const [adding, setAdding] = useState(false);
  const people = usePeople((issues ?? []).map((i) => i.decided_by));
  if (!issues) return <Loading />;
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted">Konflik atau ambiguitas di dalam pedoman beserta keputusannya.</p>
        {canAdd && <Button size="sm" onClick={() => setAdding(true)}>Catat isu</Button>}
      </div>
      {!issues.length && <Empty>Belum ada isu tercatat.</Empty>}
      {issues.map((i) => (
        <article key={i.id} className="rounded-lg border border-border bg-surface p-4">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="font-mono text-sm font-semibold">{i.code}</span>
              <Badge tone={ISSUE_STATUS[i.status].tone}>{ISSUE_STATUS[i.status].label}</Badge>
              {i.location && <span className="text-xs text-muted">{i.location}</span>}
            </div>
            {canDecide && <Button size="sm" onClick={() => setDeciding(i)}>Putuskan</Button>}
          </div>
          <p className="mt-2 text-sm">{i.description}</p>
          {i.proposed_resolution && <p className="mt-2 text-sm"><span className="text-muted">Usulan:</span> {i.proposed_resolution}</p>}
          {i.decision && (
            <p className="mt-2 rounded-md bg-background px-3 py-2 text-sm">
              <span className="text-muted">Keputusan:</span> {i.decision}
              <span className="block text-xs text-muted">
                {i.decided_by ? <PersonName id={i.decided_by} people={people} /> : "seed"} · {formatDate(i.decided_at)}
              </span>
            </p>
          )}
        </article>
      ))}
      <DecideIssueDialog issue={deciding} onClose={() => setDeciding(null)} onDone={() => { setDeciding(null); reload(); }} />
      <AddIssueDialog guidelineId={guidelineId} open={adding} onClose={() => setAdding(false)} onDone={() => { setAdding(false); reload(); }} />
    </div>
  );
}

function DecideIssueDialog({ issue, onClose, onDone }: { issue: GuidelineIssue | null; onClose: () => void; onDone: () => void }) {
  const [error, setError] = useState<string>();
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      await api(`/admin/guideline-issues/${issue!.id}/decision`, {
        method: "POST",
        body: JSON.stringify({ decision: f.get("decision"), status: f.get("status") }),
      });
      onDone();
    } catch (err) {
      setError(errorMessage(err));
    }
  }
  return (
    <Dialog open={!!issue} onClose={onClose} title={`Keputusan ${issue?.code ?? ""}`}>
      <form onSubmit={submit} className="space-y-3">
        <p className="text-sm">{issue?.description}</p>
        <Field label="Keputusan">
          <textarea name="decision" required rows={3} defaultValue={issue?.decision ?? issue?.proposed_resolution ?? ""} className={inputClass} />
        </Field>
        <Field label="Status">
          <select name="status" defaultValue="resolved" className={inputClass}>
            <option value="resolved">Selesai (diputuskan pemilik pedoman)</option>
            <option value="provisional">Keputusan sementara</option>
          </select>
        </Field>
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary">Simpan</Button>
        </div>
      </form>
    </Dialog>
  );
}

function AddIssueDialog({ guidelineId, open, onClose, onDone }: { guidelineId: string; open: boolean; onClose: () => void; onDone: () => void }) {
  const [error, setError] = useState<string>();
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const pages = String(f.get("pages") ?? "").split(/[,\s]+/).filter(Boolean).map(Number);
    try {
      await api(`/admin/guidelines/${guidelineId}/issues`, {
        method: "POST",
        body: JSON.stringify({
          code: f.get("code"),
          description: f.get("description"),
          location: f.get("location") || null,
          proposed_resolution: f.get("proposed_resolution") || null,
          pages: pages.length ? pages : null,
        }),
      });
      onDone();
    } catch (err) {
      setError(errorMessage(err));
    }
  }
  return (
    <Dialog open={open} onClose={onClose} title="Catat isu pedoman">
      <form onSubmit={submit} className="space-y-3">
        <div className="grid grid-cols-3 gap-3">
          <Field label="Kode"><input name="code" required placeholder="K14" className={inputClass} /></Field>
          <Field label="Halaman" hint="pisahkan koma"><input name="pages" className={inputClass} /></Field>
          <Field label="Lokasi"><input name="location" placeholder="hlm. 46 vs 106" className={inputClass} /></Field>
        </div>
        <Field label="Masalah"><textarea name="description" required rows={3} className={inputClass} /></Field>
        <Field label="Usulan"><textarea name="proposed_resolution" rows={2} className={inputClass} /></Field>
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary">Simpan</Button>
        </div>
      </form>
    </Dialog>
  );
}

// --- info ----------------------------------------------------------------------------------------

function GuidelineFile({ g, canEdit, reload }: { g: GuidelineSummary; canEdit: boolean; reload: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  async function upload(file: File) {
    setBusy(true);
    setError(undefined);
    try {
      const body = new FormData();
      body.append("file", file);
      await api(`/admin/guidelines/${g.id}/file`, { method: "POST", body });
      reload();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="space-y-2 rounded-md border border-border p-3 text-sm">
      <p className="font-medium">File PDF pedoman</p>
      {g.file_id ? (
        <a className="text-accent underline" href={`/api/v1/admin/guidelines/${g.id}/file`} target="_blank" rel="noreferrer">Lihat PDF</a>
      ) : (
        <p className="text-muted">Belum diunggah.</p>
      )}
      {canEdit && (
        <label className="block text-xs">
          <span className="text-muted">{g.file_id ? "Ganti file" : "Unggah file"} (PDF, maks. 50 MB): </span>
          <input
            type="file"
            accept="application/pdf"
            disabled={busy}
            aria-label="Unggah PDF pedoman"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void upload(f);
              e.target.value = "";
            }}
          />
        </label>
      )}
      <ErrorBox>{error}</ErrorBox>
    </div>
  );
}

function InfoTab({ g, canEdit, reload }: { g: GuidelineSummary; canEdit: boolean; reload: () => void }) {
  const [error, setError] = useState<string>();
  const [saved, setSaved] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const val = (k: string) => (String(f.get(k) ?? "").trim() || null);
    try {
      await api(`/admin/guidelines/${g.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          title: val("title"),
          issuer: val("issuer"),
          document_number: val("document_number"),
          issued_on: val("issued_on"),
          status: val("status"),
          page_count: val("page_count") ? Number(val("page_count")) : null,
          notes: val("notes"),
        }),
      });
      setSaved(true);
      setError(undefined);
      reload();
    } catch (err) {
      setError(errorMessage(err));
    }
  }
  return (
    <Card>
      <form onSubmit={submit} className="space-y-3">
        <fieldset disabled={!canEdit} className="space-y-3">
          <Field label="Judul"><input name="title" defaultValue={g.title} required className={inputClass} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Penerbit"><input name="issuer" defaultValue={g.issuer ?? ""} className={inputClass} /></Field>
            <Field label="Nomor SK"><input name="document_number" defaultValue={g.document_number ?? ""} className={inputClass} /></Field>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <Field label="Tanggal terbit"><input type="date" name="issued_on" defaultValue={g.issued_on ?? ""} className={inputClass} /></Field>
            <Field label="Jumlah halaman"><input type="number" name="page_count" defaultValue={g.page_count ?? ""} className={inputClass} /></Field>
            <Field label="Status">
              <select name="status" defaultValue={g.status} className={inputClass}>
                <option value="draft">Draft</option>
                <option value="active">Berlaku</option>
                <option value="superseded">Digantikan</option>
                <option value="archived">Diarsipkan</option>
              </select>
            </Field>
          </div>
          <Field label="Catatan"><textarea name="notes" rows={3} defaultValue={g.notes ?? ""} className={inputClass} /></Field>
        </fieldset>
        <GuidelineFile g={g} canEdit={canEdit} reload={reload} />
        <ErrorBox>{error}</ErrorBox>
        {canEdit && (
          <div className="flex items-center justify-end gap-3">
            {saved && <span className="text-sm text-emerald-700">Tersimpan.</span>}
            <Button type="submit" variant="primary">Simpan</Button>
          </div>
        )}
      </form>
    </Card>
  );
}
