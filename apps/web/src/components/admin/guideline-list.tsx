"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { hasRole, scopeName } from "@/lib/access";
import { api } from "@/lib/api";
import { formatDate, RULE_STATUS, SCOPE_LABEL } from "@/lib/format";
import type { GuidelineSummary, RuleStatus, ScopeType } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Dialog, Empty, ErrorBox, Field, inputClass, Loading } from "../ui";
import { useAdmin } from "./admin-context";
import { AuthoringSteps } from "./authoring-guide";

export function GuidelineList() {
  const { me, org } = useAdmin();
  const list = useApi<GuidelineSummary[]>("/admin/guidelines");
  const [creating, setCreating] = useState(false);
  const canCreate = me?.roles.some((r) => r.role === "template_admin" || r.role === "super_admin");
  const wantNew = useSearchParams().get("new") === "1";
  useEffect(() => {
    if (!wantNew) return;
    setCreating(true); // eslint-disable-line react-hooks/set-state-in-effect -- dibaca sekali dari URL
    history.replaceState(null, "", window.location.pathname);
  }, [wantNew]);

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="font-display text-[1.75rem] font-semibold leading-tight">Pedoman</h1>
          <p className="mt-1 text-sm text-muted">Sumber resmi aturan format. Setiap nilai template harus menunjuk aturan di sini.</p>
        </div>
        {canCreate && <Button variant="primary" onClick={() => setCreating(true)}>Pedoman baru</Button>}
      </div>
      <ErrorBox>{list.error && errorMessage(list.error)}</ErrorBox>
      {list.loading && !list.data ? (
        <Loading />
      ) : !list.data?.length ? (
        <Empty>Belum ada pedoman yang dapat Anda akses.</Empty>
      ) : (
        <ul className="space-y-3">
          {list.data.map((g) => {
            const total = Object.values(g.rule_counts ?? {}).reduce((a, b) => a + (b ?? 0), 0);
            return (
              <li key={g.id} className="rounded-lg border border-border bg-surface p-4 transition-colors hover:border-accent/50">
                <Link href={`/admin/guidelines/${g.id}`} className="block">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <div>
                      <p className="font-mono text-xs text-muted">{g.code}</p>
                      <p className="font-medium">{g.title}</p>
                    </div>
                    <p className="text-sm text-muted">
                      {SCOPE_LABEL[g.scope_type]}: {scopeName(g.scope_type, g.scope_id, org)} · terbit {formatDate(g.issued_on)}
                    </p>
                  </div>
                  <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
                    <span className="text-muted">{total} aturan:</span>
                    {(Object.entries(g.rule_counts ?? {}) as [RuleStatus, number][]).map(([s, n]) => (
                      <Badge key={s} tone={RULE_STATUS[s].tone}>{RULE_STATUS[s].label} {n}</Badge>
                    ))}
                    {!!g.open_issues && <Badge tone="amber">{g.open_issues} isu belum selesai</Badge>}
                  </div>
                </Link>
                {g.progress && hasRole(me, ["template_admin"], { type: g.scope_type, id: g.scope_id }, org) && (
                  <div className="mt-4 border-t border-border pt-3">
                    <AuthoringSteps guideline={g} compact />
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
      <CreateGuidelineDialog
        open={creating}
        onClose={() => setCreating(false)}
        onCreated={() => {
          setCreating(false);
          list.reload();
        }}
        canUse={(type, id) => hasRole(me, ["template_admin"], { type, id }, org)}
      />
    </div>
  );
}

function CreateGuidelineDialog({
  open,
  onClose,
  onCreated,
  canUse,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
  canUse: (t: ScopeType, id: string | null) => boolean;
}) {
  const { org } = useAdmin();
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const scopes = [
    ...(org?.universities.map((u) => ({ key: `university:${u.id}`, label: `Universitas — ${u.name}`, t: "university" as const, id: u.id })) ?? []),
    ...(org?.faculties.map((f) => ({ key: `faculty:${f.id}`, label: `Fakultas — ${f.name}`, t: "faculty" as const, id: f.id })) ?? []),
    ...(org?.study_programs.map((s) => ({ key: `study_program:${s.id}`, label: `Prodi — ${s.name}`, t: "study_program" as const, id: s.id })) ?? []),
  ].filter((s) => canUse(s.t, s.id));

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const [scope_type, scope_id] = String(f.get("scope")).split(":");
    const body = Object.fromEntries(
      ["code", "title", "issuer", "document_number", "issued_on", "page_count", "notes"]
        .map((k) => [k, String(f.get(k) ?? "").trim()])
        .filter(([, v]) => v !== ""),
    );
    setBusy(true);
    setError(undefined);
    try {
      await api("/admin/guidelines", {
        method: "POST",
        body: JSON.stringify({ ...body, page_count: body.page_count ? Number(body.page_count) : undefined, scope_type, scope_id }),
      });
      onCreated();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} title="Pedoman baru">
      <form onSubmit={submit} className="space-y-3">
        <Field label="Berlaku untuk">
          <select name="scope" required className={inputClass}>
            {scopes.map((s) => <option key={s.key} value={s.key}>{s.label}</option>)}
          </select>
        </Field>
        <Field label="Kode" hint="huruf kapital, angka, tanda -">
          <input name="code" required pattern="[A-Z0-9\-]{3,64}" placeholder="FMIPA-USK-2024" className={inputClass} />
        </Field>
        <Field label="Judul" hint="[Fakultas] - [Universitas]"><input name="title" required placeholder="Fakultas Kelautan dan Perikanan - Universitas Syiah Kuala" className={inputClass} /></Field>
        <Field label="Penerbit"><input name="issuer" className={inputClass} /></Field>
        <div className="grid grid-cols-3 gap-3">
          <Field label="Nomor SK"><input name="document_number" className={inputClass} /></Field>
          <Field label="Tanggal terbit"><input name="issued_on" type="date" className={inputClass} /></Field>
          <Field label="Jumlah halaman"><input name="page_count" type="number" min={1} className={inputClass} /></Field>
        </div>
        <Field label="Catatan"><textarea name="notes" rows={2} className={inputClass} /></Field>
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={busy || !scopes.length}>Simpan</Button>
        </div>
      </form>
    </Dialog>
  );
}
