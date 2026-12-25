"use client";

import { Archive, ArrowLeft, Check } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { hasRole, isGeneralFor, scopeName } from "@/lib/access";
import { api } from "@/lib/api";
import { formatDate, formatValue, RULE_STATUS, ruleGroup, SCOPE_LABEL, VERSION_STATUS } from "@/lib/format";
import type { CheckResult, GuidelineRule, GuidelineSummary, RuleValue, Template, TemplateRuleRow, VersionDetail, VersionStatus } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Card, Dialog, Empty, ErrorBox, Field, inputClass, Loading, Notice, Tabs, inputBase } from "../ui";
import { PersonName, useAdmin, usePeople } from "./admin-context";
import { RuleValueInput } from "./rule-value-input";
import { StructureEditor } from "./structure-editor";

type Tab = "rules" | "structure" | "extends" | "history";

const DECISION_LABEL = { approve: "Disetujui", request_changes: "Minta perubahan", reject: "Ditolak" } as const;

const STEPS: { id: VersionStatus; label: string; hint: string }[] = [
  { id: "draft", label: "Draf", hint: "Admin menyusun aturan & struktur" },
  { id: "in_review", label: "Dalam review", hint: "Approver memeriksa terhadap pedoman" },
  { id: "published", label: "Terbit", hint: "Dipakai mahasiswa; isi dibekukan" },
];

/** Alur versi template sebagai langkah berurutan (lebih mudah dipahami daripada satu label status). */
function VersionSteps({ status }: { status: VersionStatus }) {
  if (status === "archived") {
    return <p className="mt-3 inline-flex items-center gap-1.5 rounded-md bg-subtle px-2.5 py-1 text-xs text-muted"><Archive aria-hidden className="size-3.5" /> Versi ini diarsipkan dan tidak dipakai untuk dokumen baru.</p>;
  }
  const current = STEPS.findIndex((st) => st.id === status);
  return (
    <ol aria-label="Tahap versi template" className="mt-4 flex flex-wrap items-start gap-x-2 gap-y-3">
      {STEPS.map((st, i) => {
        const done = i < current || status === "published";
        const now = i === current;
        return (
          <li key={st.id} aria-current={now ? "step" : undefined} className="flex items-start gap-2">
            {i > 0 && <span aria-hidden className={`mt-3.5 h-0.5 w-8 ${i <= current ? "bg-ink" : "border-t-2 border-dashed border-border-strong"}`} />}
            <span className={`grid size-7 shrink-0 place-items-center rounded-full border border-border text-[11px] font-medium tabular-nums ${done && !now ? "border-transparent bg-emerald-50 text-teal" : now ? "border-accent bg-accent text-white" : "bg-surface text-ink/50"}`}>
              {done && !now ? <Check aria-hidden className="size-3.5" /> : i + 1}
            </span>
            <span className="leading-tight">
              <span className={`block text-sm ${now ? "font-medium text-foreground" : done ? "font-medium" : "text-muted"}`}>{st.label}</span>
              <span className="block max-w-44 text-xs text-muted">{st.hint}</span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}

export function TemplateVersionDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { me, org } = useAdmin();
  const d = useApi<VersionDetail>(`/admin/template-versions/${id}`);
  const check = useApi<CheckResult>(`/admin/template-versions/${id}/check`);
  const [tab, setTab] = useState<Tab>("rules");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [reviewing, setReviewing] = useState<"request_changes" | "reject" | null>(null);
  const [linkedNotice, setLinkedNotice] = useState<number | null>(null);
  // Datang dari wizard "Template baru": tampilkan sekali berapa aturan yang otomatis ditautkan.
  useEffect(() => {
    const n = new URLSearchParams(window.location.search).get("linked");
    if (n !== null) {
      setLinkedNotice(Number(n)); // eslint-disable-line react-hooks/set-state-in-effect -- dibaca sekali dari URL
      history.replaceState(null, "", window.location.pathname);
    }
  }, []);
  const people = usePeople([d.data?.version.created_by, d.data?.version.published_by, ...(d.data?.approvals.map((a) => a.reviewer_id) ?? [])]);

  if (d.error) return <ErrorBox>{errorMessage(d.error)}</ErrorBox>;
  if (!d.data) return <Loading />;
  const { template: t, version: v } = d.data;
  const scope = { type: t.scope_type, id: t.scope_id };
  const canEdit = hasRole(me, ["template_admin"], scope, org);
  const canReview = hasRole(me, ["template_approver"], scope, org);
  const isCreator = !!me && me.user.id === v.created_by;
  const draft = v.status === "draft";
  const last = d.data.approvals[d.data.approvals.length - 1];
  const approvedSinceSubmit = !!last && last.decision === "approve" && (!v.submitted_at || last.decided_at >= v.submitted_at);

  function reload() {
    d.reload();
    check.reload();
  }

  async function act(path: string, body?: object, after?: () => void) {
    setBusy(true);
    setError(undefined);
    try {
      await api(`/admin/template-versions/${id}/${path}`, { method: "POST", body: body ? JSON.stringify(body) : undefined });
      after?.();
      reload();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!confirm(`Hapus draft v${v.version}? Tindakan ini tidak dapat dibatalkan.`)) return;
    try {
      await api(`/admin/template-versions/${id}`, { method: "DELETE" });
      router.push("/admin/templates");
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  async function download() {
    const snap = await api<{ template: { code: string; version: string } }>(`/admin/template-versions/${id}/snapshot`);
    const url = URL.createObjectURL(new Blob([JSON.stringify(snap, null, 2)], { type: "application/json" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: `${snap.template.code}-${snap.template.version}.json` });
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-5">
      {linkedNotice !== null && (
        <Notice>
          Template dibuat dari pedoman: {linkedNotice} aturan otomatis ditautkan. Lengkapi struktur di tab <b>Struktur</b>; aturan yang belum
          ada di pedoman dicatat dulu di menu Pedoman (Susun dari peraturan), lalu pilih <b>Tautkan dari pedoman</b>.
        </Notice>
      )}
      <div>
        <Link href="/admin/templates" className="inline-flex items-center gap-1 text-sm text-muted hover:text-foreground"><ArrowLeft aria-hidden className="size-3.5" /> Template</Link>
        <p className="mt-2 font-mono text-xs text-muted">{t.code}</p>
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="font-display text-[1.75rem] font-semibold leading-tight">{t.name}</h1>
        </div>
        <div className="mt-2 flex flex-wrap items-center gap-2 text-sm">
          <span className="font-mono">v{v.version}</span>
          <Badge tone={VERSION_STATUS[v.status].tone}>{VERSION_STATUS[v.status].label}</Badge>
          {v.is_dummy && <Badge tone="purple">DUMMY</Badge>}
          {t.is_base && <Badge tone="blue">Base</Badge>}
          <span className="text-muted">
            {SCOPE_LABEL[t.scope_type]}: {scopeName(t.scope_type, t.scope_id, org)} · layout pack {v.layout_pack_name} {v.layout_pack_version} · registry {v.registry_version}
          </span>
        </div>
        <VersionSteps status={v.status} />
        <p className="mt-1 text-xs text-muted">
          Dibuat {v.created_by ? <>oleh <PersonName id={v.created_by} people={people} /></> : "oleh sistem (seed)"}, {formatDate(v.created_at, true)}
          {v.submitted_at && <> · diajukan {formatDate(v.submitted_at, true)}</>}
          {v.published_at && <> · terbit oleh <PersonName id={v.published_by} people={people} />, {formatDate(v.published_at, true)}</>}
          {v.content_hash && <> · hash <span className="font-mono">{v.content_hash.slice(0, 12)}…</span></>}
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {draft && canEdit && <Button variant="primary" disabled={busy} onClick={() => act("submit")}>Ajukan review</Button>}
        {draft && canEdit && <Button variant="danger" disabled={busy} onClick={remove}>Hapus draft</Button>}
        {v.status === "in_review" && canReview && !isCreator && (
          <>
            <Button variant="primary" disabled={busy} onClick={() => act("reviews", { decision: "approve" })}>Setujui</Button>
            <Button disabled={busy} onClick={() => setReviewing("request_changes")}>Minta perubahan</Button>
            <Button variant="danger" disabled={busy} onClick={() => setReviewing("reject")}>Tolak</Button>
            <Button
              variant="primary"
              disabled={busy || !approvedSinceSubmit || !check.data?.publishable}
              title={!approvedSinceSubmit ? "Butuh persetujuan reviewer terlebih dahulu" : !check.data?.publishable ? "Masih ada syarat terbit yang belum terpenuhi" : undefined}
              onClick={() => confirm("Terbitkan versi ini? Isinya akan dibekukan permanen.") && act("publish")}
            >
              Terbitkan
            </Button>
          </>
        )}
        {v.status === "in_review" && isCreator && <span className="text-sm text-muted">Menunggu review approver lain (pembuat versi tidak boleh me-review).</span>}
        {(v.status === "published" || v.status === "in_review") && (canEdit || canReview) && (
          <Button disabled={busy} onClick={() => confirm("Arsipkan versi ini?") && act("archive")}>Arsipkan</Button>
        )}
        <Button variant="ghost" onClick={download}>Unduh JSON</Button>
      </div>
      <ErrorBox>{error}</ErrorBox>

      <CheckPanel check={check.data} status={v.status} />

      <Tabs<Tab>
        value={tab}
        onChange={setTab}
        tabs={[
          { id: "rules", label: `Aturan (${d.data.rules.length})` },
          { id: "structure", label: `Struktur (${d.data.structure?.length ?? 0})` },
          { id: "extends", label: `Induk (${d.data.extends.length})` },
          { id: "history", label: `Riwayat review (${d.data.approvals.length})` },
        ]}
      />
      {tab === "rules" && <RulesTab detail={d.data} editable={draft && canEdit} reload={reload} />}
      {tab === "structure" && (
        <StructureEditor key={id} id={id} structure={d.data.structure} editable={draft && canEdit} reload={reload} />
      )}
      {tab === "extends" && <ExtendsTab id={id} detail={d.data} editable={draft && canEdit} reload={reload} />}
      {tab === "history" &&
        (d.data.approvals.length ? (
          <ul className="space-y-2">
            {d.data.approvals.map((a) => (
              <li key={a.id} className="rounded-lg border border-border bg-surface px-4 py-3 text-sm">
                <div className="flex items-center gap-2">
                  <Badge tone={a.decision === "approve" ? "green" : a.decision === "reject" ? "red" : "amber"}>{DECISION_LABEL[a.decision]}</Badge>
                  <span><PersonName id={a.reviewer_id} people={people} /></span>
                  <span className="text-muted">{formatDate(a.decided_at, true)}</span>
                </div>
                {a.notes && <p className="mt-1">{a.notes}</p>}
              </li>
            ))}
          </ul>
        ) : (
          <Empty>Belum ada review.</Empty>
        ))}

      <ReviewDialog
        decision={reviewing}
        onClose={() => setReviewing(null)}
        onSubmit={(notes) => act("reviews", { decision: reviewing, notes }, () => setReviewing(null))}
      />
    </div>
  );
}

function CheckPanel({ check, status }: { check: CheckResult | undefined; status: VersionDetail["version"]["status"] }) {
  const [all, setAll] = useState(false);
  if (!check) return null;
  if (status === "published" || status === "archived") {
    return <Notice>Versi ini {VERSION_STATUS[status].label.toLowerCase()} dan isinya beku. Buat versi baru untuk perubahan.</Notice>;
  }
  const list = all ? check.publish_blockers : check.publish_blockers.slice(0, 8);
  return (
    <Card
      title="Pemeriksaan"
      actions={
        <>
          <Badge tone={check.renderable ? "green" : "red"}>{check.renderable ? "Dapat dirender" : "Belum dapat dirender"}</Badge>
          <Badge tone={check.publishable ? "green" : "amber"}>{check.publishable ? "Siap terbit" : `${check.publish_blockers.length} syarat terbit belum terpenuhi`}</Badge>
        </>
      }
    >
      {check.render_errors.length > 0 && (
        <div className="mb-3">
          <p className="text-sm font-medium text-danger">Kesalahan render</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm">{check.render_errors.map((e) => <li key={e}>{e}</li>)}</ul>
        </div>
      )}
      {check.publish_blockers.length > 0 ? (
        <>
          <ul className="list-disc space-y-0.5 pl-5 text-sm text-muted">{list.map((e) => <li key={e}>{e}</li>)}</ul>
          {check.publish_blockers.length > 8 && (
            <button type="button" className="mt-2 text-sm text-accent underline" onClick={() => setAll(!all)}>
              {all ? "Ringkas" : `Tampilkan semua (${check.publish_blockers.length})`}
            </button>
          )}
        </>
      ) : (
        <p className="text-sm text-emerald-700">Semua aturan wajib bernilai, disetujui, dan bersumber.</p>
      )}
    </Card>
  );
}

function ReviewDialog({ decision, onClose, onSubmit }: { decision: "request_changes" | "reject" | null; onClose: () => void; onSubmit: (notes: string) => void }) {
  const [notes, setNotes] = useState("");
  return (
    <Dialog open={!!decision} onClose={onClose} title={decision === "reject" ? "Tolak versi" : "Minta perubahan"}>
      <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); onSubmit(notes); setNotes(""); }}>
        <p className="text-sm text-muted">
          {decision === "reject" ? "Versi akan diarsipkan dan tidak dapat diterbitkan." : "Versi kembali ke draft agar dapat diperbaiki admin template."}
        </p>
        <Field label="Catatan untuk admin template">
          <textarea required rows={4} className={inputClass} value={notes} onChange={(e) => setNotes(e.target.value)} />
        </Field>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant={decision === "reject" ? "danger" : "primary"}>Kirim</Button>
        </div>
      </form>
    </Dialog>
  );
}

// --- aturan --------------------------------------------------------------------------------------

function RulesTab({ detail, editable, reload }: { detail: VersionDetail; editable: boolean; reload: () => void }) {
  const { registry } = useAdmin();
  const [q, setQ] = useState("");
  const [onlyProblems, setOnlyProblems] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const shown = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return detail.rules.filter(
      (r) =>
        (!needle || [r.rule_key, r.guideline_rule_code ?? "", r.source_quote ?? ""].some((s) => s.toLowerCase().includes(needle))) &&
        (!onlyProblems || r.status !== "approved"),
    );
  }, [detail.rules, q, onlyProblems]);
  const missing = Object.keys(registry?.rules ?? {}).filter((k) => !detail.rules.some((r) => r.rule_key === k));

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <input className={`${inputBase} w-72`} placeholder="Cari kunci, kode, kutipan…" value={q} onChange={(e) => setQ(e.target.value)} />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={onlyProblems} onChange={(e) => setOnlyProblems(e.target.checked)} /> Hanya yang belum disetujui
        </label>
        <span className="text-sm text-muted">{shown.length} aturan</span>
        <span className="ml-auto flex gap-2">
          {editable && <LinkGuidelineButton versionId={detail.version.id} template={detail.template} onDone={reload} />}
          {editable && missing.length > 0 && <Button size="sm" onClick={() => setAdding(true)}>Tambah aturan</Button>}
        </span>
      </div>
      {detail.extends.length > 0 && (
        <p className="text-xs text-muted">Hanya aturan milik versi ini yang ditampilkan; aturan lain diwarisi dari induk (lihat tab Induk dan snapshot).</p>
      )}
      <div className="overflow-x-auto rounded-lg border border-border bg-surface shadow-card">
        <table className="data-table w-full text-sm">
          <thead className="border-b border-border bg-background text-left text-xs font-medium text-muted">
            <tr>
              <th className="px-3 py-2">Aturan</th>
              <th className="px-3 py-2">Nilai</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">Sumber pedoman</th>
              {editable && <th className="px-3 py-2" />}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {shown.map((r) => (
              <tr key={r.rule_key} className="align-top">
                <td className="px-3 py-2">
                  <p className="font-mono text-xs">{r.rule_key}</p>
                  <p className="text-xs text-muted">{ruleGroup(r.rule_key)}{r.required ? " · wajib" : ""}</p>
                </td>
                <td className="px-3 py-2 font-medium">{formatValue(r.value, registry?.rules[r.rule_key])}</td>
                <td className="px-3 py-2"><Badge tone={RULE_STATUS[r.status].tone}>{RULE_STATUS[r.status].label}</Badge></td>
                <td className="max-w-md px-3 py-2 text-xs">
                  {r.guideline_rule_code ? (
                    <>
                      <span className="font-mono">{r.guideline_rule_code}</span>
                      {r.source_page && <span className="text-muted"> · hlm. {r.source_page}</span>}
                      {r.source_quote && <q className="block italic">{r.source_quote}</q>}
                    </>
                  ) : (
                    <span className="text-muted">tanpa sumber</span>
                  )}
                  {r.override_reason && <p className="mt-1 text-sky-800">Override: {r.override_reason}</p>}
                  {r.note && <p className="mt-1 text-amber-800">Catatan: {r.note}</p>}
                </td>
                {editable && (
                  <td className="px-3 py-2 text-right">
                    <Button size="sm" variant="ghost" onClick={() => setEditing(r.rule_key)}>Ubah</Button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {(editing || adding) && (
        <RuleSourceDialog
          detail={detail}
          ruleKey={editing}
          candidates={adding ? missing : []}
          onClose={() => { setEditing(null); setAdding(false); }}
          onSaved={() => { setEditing(null); setAdding(false); reload(); }}
        />
      )}
    </div>
  );
}

function RuleSourceDialog({
  detail,
  ruleKey,
  candidates,
  onClose,
  onSaved,
}: {
  detail: VersionDetail;
  ruleKey: string | null;
  candidates: string[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const { registry } = useAdmin();
  const current: TemplateRuleRow | undefined = detail.rules.find((r) => r.rule_key === ruleKey);
  const [key, setKey] = useState(ruleKey ?? "");
  const [choice, setChoice] = useState<string>(current?.guideline_rule_id ?? "");
  const [overrideReason, setOverrideReason] = useState(current?.override_reason ?? "");
  const [note, setNote] = useState(current?.note ?? "");
  const [dummyValue, setDummyValue] = useState<RuleValue>(current?.value ?? null);
  const [error, setError] = useState<string>();
  const guidelines = useApi<GuidelineSummary[]>("/admin/guidelines");
  const [options, setOptions] = useState<(GuidelineRule & { guideline: string })[]>();
  const isDummy = detail.version.is_dummy;

  // Muat aturan pedoman dengan kunci yang sama dari semua pedoman yang dapat diakses.
  useEffect(() => {
    if (!key || !guidelines.data) return;
    let alive = true;
    Promise.all(
      guidelines.data.map((g) =>
        api<GuidelineRule[]>(`/admin/guidelines/${g.id}/rules?rule_key=${encodeURIComponent(key)}`)
          .then((rs) => rs.map((r) => ({ ...r, guideline: g.code })))
          .catch(() => []),
      ),
    ).then((lists) => alive && setOptions(lists.flat().filter((r) => r.status !== "deprecated")));
    return () => {
      alive = false;
    };
  }, [key, guidelines.data]);

  async function save(body: object) {
    setError(undefined);
    try {
      await api(`/admin/template-versions/${detail.version.id}/rules/${key}`, { method: "PUT", body: JSON.stringify(body) });
      onSaved();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  async function removeRow() {
    try {
      await api(`/admin/template-versions/${detail.version.id}/rules/${key}`, { method: "DELETE" });
      onSaved();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  const spec = key ? registry?.rules[key] : undefined;
  return (
    <Dialog open onClose={onClose} title={ruleKey ? `Sumber nilai — ${ruleKey}` : "Tambah aturan"} wide>
      <div className="space-y-4">
        {!ruleKey && (
          <Field label="Kunci aturan">
            <select className={inputClass} value={key} onChange={(e) => { setKey(e.target.value); setChoice(""); setOptions(undefined); }}>
              <option value="">— pilih —</option>
              {candidates.sort().map((k) => <option key={k}>{k}</option>)}
            </select>
          </Field>
        )}
        {key && (
          <>
            <p className="text-sm text-muted">
              Nilai template selalu diambil dari aturan pedoman. Untuk mengoreksi nilai, ubah aturannya di halaman pedoman.
            </p>
            {!options ? (
              <Loading label="Mencari aturan pedoman…" />
            ) : !options.length ? (
              <Empty>Belum ada aturan pedoman untuk <code>{key}</code>. Tambahkan dulu di halaman pedoman.</Empty>
            ) : (
              <ul className="space-y-2">
                {options.map((o) => (
                  <li key={o.id}>
                    <label className={`flex cursor-pointer gap-3 rounded-md border p-3 text-sm ${choice === o.id ? "border-accent bg-accent/5" : "border-border"}`}>
                      <input type="radio" name="gr" checked={choice === o.id} onChange={() => setChoice(o.id)} />
                      <span className="flex-1">
                        <span className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-xs">{o.code}</span>
                          <span className="font-medium">{formatValue(o.candidate_value, spec)}</span>
                          <Badge tone={RULE_STATUS[o.status].tone}>{RULE_STATUS[o.status].label}</Badge>
                        </span>
                        <span className="mt-1 block text-xs text-muted">
                          {o.guideline}{o.source_page && ` · hlm. ${o.source_page}`} · <q className="italic">{o.source_quote}</q>
                        </span>
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            )}
            {detail.extends.length > 0 && (
              <Field label="Alasan override" hint="wajib bila nilai berbeda dari induk">
                <input className={inputClass} value={overrideReason} onChange={(e) => setOverrideReason(e.target.value)} />
              </Field>
            )}
            <Field label="Catatan (opsional, menimpa catatan pedoman di template ini)">
              <input className={inputClass} value={note} onChange={(e) => setNote(e.target.value)} />
            </Field>
            {isDummy && spec && registry && (
              <Card title="Template DUMMY: nilai tanpa sumber">
                <RuleValueInput spec={spec} registry={registry} value={dummyValue} onChange={setDummyValue} />
                <Button size="sm" className="mt-2" onClick={() => save({ value: dummyValue, note: note || null })}>Simpan nilai DUMMY</Button>
              </Card>
            )}
            <ErrorBox>{error}</ErrorBox>
            <div className="flex flex-wrap justify-between gap-2">
              <div className="flex gap-2">
                {current && <Button variant="danger" onClick={removeRow}>Hapus dari versi</Button>}
                <Button onClick={() => save({ value: null, note: note || null })}>Tandai belum diketahui</Button>
              </div>
              <div className="flex gap-2">
                <Button onClick={onClose}>Batal</Button>
                <Button
                  variant="primary"
                  disabled={!choice}
                  onClick={() => save({ guideline_rule_id: choice, override_reason: overrideReason || null, note: note || null })}
                >
                  Tautkan
                </Button>
              </div>
            </div>
          </>
        )}
      </div>
    </Dialog>
  );
}

function ExtendsTab({ id, detail, editable, reload }: { id: string; detail: VersionDetail; editable: boolean; reload: () => void }) {
  const { org } = useAdmin();
  const templates = useApi<Template[]>(editable ? "/admin/templates" : null);
  const [error, setError] = useState<string>();
  const child = { type: detail.template.scope_type, id: detail.template.scope_id };
  // Induk: base template, atau template umum fakultas/universitas di atas template ini (untuk ketentuan khusus prodi).
  const bases = (templates.data ?? [])
    .filter((t) => t.id !== detail.template.id && (t.is_base || isGeneralFor({ type: t.scope_type, id: t.scope_id }, child, org)))
    .flatMap((t) => (t.versions ?? []).filter((v) => v.status === "published").map((v) => ({ id: v.id, ref: `${t.name} (${t.code}@${v.version})` })));

  async function setParents(parents: { parent_version_id: string; priority: number }[]) {
    setError(undefined);
    try {
      await api(`/admin/template-versions/${id}/extends`, { method: "PUT", body: JSON.stringify({ parents }) });
      reload();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  const current = detail.extends.map((e) => ({ parent_version_id: e.parent_version_id, priority: e.priority }));
  return (
    <div className="space-y-3">
      <p className="text-sm text-muted">
        Aturan induk diterapkan dari prioritas terkecil; aturan versi ini menimpa induk. Nilai yang berbeda dari induk wajib diberi alasan override.
        Hasil resolusi dibekukan saat terbit. Prodi tanpa panduan sendiri dapat memakai template umum fakultas sebagai induk, lalu
        menambahkan ketentuan khususnya di tab Aturan.
      </p>
      {!detail.extends.length ? (
        <Empty>Tidak mewarisi template lain.</Empty>
      ) : (
        <ul className="divide-y divide-border rounded-lg border border-border bg-surface shadow-card">
          {detail.extends.map((e) => (
            <li key={e.parent_version_id} className="flex items-center justify-between px-4 py-2 text-sm">
              <span><span className="font-mono">{e.parent_ref}</span> <span className="text-muted">· prioritas {e.priority}</span></span>
              {editable && (
                <Button size="sm" variant="ghost" onClick={() => setParents(current.filter((c) => c.parent_version_id !== e.parent_version_id))}>Lepas</Button>
              )}
            </li>
          ))}
        </ul>
      )}
      {editable && (
        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            setParents([...current, { parent_version_id: String(f.get("parent")), priority: Number(f.get("priority") || 0) }]);
          }}
        >
          <Field label="Tambah induk (base template atau template umum yang sudah terbit)">
            <select name="parent" required className={inputClass}>
              <option value="">— pilih —</option>
              {bases.filter((b) => !current.some((c) => c.parent_version_id === b.id)).map((b) => <option key={b.id} value={b.id}>{b.ref}</option>)}
            </select>
          </Field>
          <Field label="Prioritas"><input name="priority" type="number" defaultValue={current.length * 10} className={`${inputBase} w-24`} /></Field>
          <Button type="submit">Tambah</Button>
        </form>
      )}
      <ErrorBox>{error}</ErrorBox>
    </div>
  );
}


/** Tautkan aturan template ke aturan pedoman yang (baru) dicatat dari peraturan resmi. */
function LinkGuidelineButton({ versionId, template, onDone }: { versionId: string; template: Template; onDone: () => void }) {
  const { org } = useAdmin();
  const guidelines = useApi<GuidelineSummary[]>("/admin/guidelines");
  const [open, setOpen] = useState(false);
  const [gid, setGid] = useState("");
  const [overwrite, setOverwrite] = useState(false);
  const [result, setResult] = useState<string>();
  const [error, setError] = useState<string>();

  async function link() {
    setError(undefined);
    try {
      const r = await api<{ linked: string[]; skipped: string[] }>(`/admin/template-versions/${versionId}/link-guideline`, {
        method: "POST", body: JSON.stringify({ guideline_id: gid, overwrite }),
      });
      setResult(`${r.linked.length} aturan ditautkan${r.skipped.length ? `, ${r.skipped.length} dilewati (sudah bersumber)` : ""}.`);
      onDone();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <>
      <Button size="sm" onClick={() => { setOpen(true); setResult(undefined); }}>Tautkan dari pedoman</Button>
      <Dialog open={open} onClose={() => setOpen(false)} title="Tautkan aturan dari pedoman">
        <div className="space-y-3 text-sm">
          <p className="text-muted">Setiap aturan yang sudah dicatat di pedoman (beserta halaman & kutipannya) dipakai template ini. Kunci yang tidak ada di pedoman tidak berubah.</p>
          <Field label="Pedoman">
            <select className={inputClass} value={gid} onChange={(e) => setGid(e.target.value)}>
              <option value="">— pilih —</option>
              {(guidelines.data ?? []).map((g) => <option key={g.id} value={g.id}>{g.title} · {scopeName(g.scope_type, g.scope_id, org)}</option>)}
            </select>
          </Field>
          <label className="flex items-center gap-2"><input type="checkbox" checked={overwrite} onChange={(e) => setOverwrite(e.target.checked)} /> Ganti juga aturan yang sudah bersumber</label>
          <p className="text-xs text-muted">Template: {template.name}</p>
          {result && <p role="status" className="text-emerald-700">{result}</p>}
          <ErrorBox>{error}</ErrorBox>
          <div className="flex justify-end gap-2">
            <Button onClick={() => setOpen(false)}>Tutup</Button>
            <Button variant="primary" disabled={!gid} onClick={link}>Tautkan</Button>
          </div>
        </div>
      </Dialog>
    </>
  );
}
