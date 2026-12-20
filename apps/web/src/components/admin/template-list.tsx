"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { hasRole, scopeName } from "@/lib/access";
import { api } from "@/lib/api";
import { formatDate, SCOPE_LABEL, VERSION_STATUS } from "@/lib/format";
import type { GuidelineSummary, ScopeType, Template, VersionDetail } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Dialog, Empty, ErrorBox, Field, inputClass, Loading } from "../ui";
import { useAdmin } from "./admin-context";
import { AuthoringSteps } from "./authoring-guide";
import { NewTemplateDialog } from "./new-template-dialog";

export function TemplateList() {
  const { me, org } = useAdmin();
  const list = useApi<Template[]>("/admin/templates");
  const [importing, setImporting] = useState(false);
  const [creating, setCreating] = useState<string | false>(false); // string = pedoman yang langsung dipilih
  const [versioning, setVersioning] = useState<Template | null>(null);
  const isAdminSomewhere = me?.roles.some((r) => r.role === "template_admin" || r.role === "super_admin");
  // Tombol "Buat template dari pedoman ini" (panduan langkah) membuka dialog dengan pedoman terpilih.
  const params = useSearchParams();
  const wanted = params.get("new");
  useEffect(() => {
    if (wanted === null) return;
    setCreating(wanted); // eslint-disable-line react-hooks/set-state-in-effect -- dibaca sekali dari URL
    history.replaceState(null, "", window.location.pathname);
  }, [wanted]);

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="font-display text-[1.75rem] font-semibold leading-tight">Template</h1>
          <p className="mt-1 text-sm text-muted">Versi published bersifat beku; perubahan dilakukan lewat versi baru.</p>
        </div>
        {isAdminSomewhere && (
          <div className="flex gap-2">
            <Button onClick={() => setImporting(true)}>Impor JSON</Button>
            <Button variant="primary" onClick={() => setCreating("")}>Template baru</Button>
          </div>
        )}
      </div>
      {isAdminSomewhere && <AuthoringPanel />}
      <ErrorBox>{list.error && errorMessage(list.error)}</ErrorBox>
      {list.loading && !list.data ? (
        <Loading />
      ) : !list.data?.length ? (
        <Empty>Belum ada template yang dapat Anda akses.</Empty>
      ) : (
        <ul className="space-y-3">
          {list.data.map((t) => (
            <li key={t.id} className="rounded-lg border border-border bg-surface p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p className="font-mono text-xs text-muted">{t.code}</p>
                  <p className="font-medium">{t.name}</p>
                  <p className="text-sm text-muted">
                    {SCOPE_LABEL[t.scope_type]}: {scopeName(t.scope_type, t.scope_id, org)}
                    {t.variant && <> · varian {t.variant}</>}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {t.is_base && <Badge tone="blue">Base</Badge>}
                  {hasRole(me, ["template_admin"], { type: t.scope_type, id: t.scope_id }, org) && (
                    <Button size="sm" onClick={() => setVersioning(t)}>Versi baru</Button>
                  )}
                </div>
              </div>
              <ul className="mt-3 divide-y divide-border rounded-md border border-border">
                {[...(t.versions ?? [])].reverse().map((v) => (
                  <li key={v.id}>
                    <Link href={`/admin/template-versions/${v.id}`} className="flex items-center justify-between gap-3 px-3 py-2 text-sm hover:bg-background">
                      <span className="flex items-center gap-2">
                        <span className="font-mono">v{v.version}</span>
                        <Badge tone={VERSION_STATUS[v.status].tone}>{VERSION_STATUS[v.status].label}</Badge>
                        {v.is_dummy && <Badge tone="purple">DUMMY</Badge>}
                      </span>
                      <span className="text-xs text-muted">
                        {v.published_at ? `terbit ${formatDate(v.published_at)}` : `dibuat ${formatDate(v.created_at)}`}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      )}
      <ImportDialog open={importing} onClose={() => setImporting(false)} />
      <NewTemplateDialog open={creating !== false} initialGuidelineId={creating || undefined} onClose={() => setCreating(false)} />
      <NewVersionDialog template={versioning} onClose={() => setVersioning(null)} />
    </div>
  );
}

/** Panduan "menambah template": lima langkah per pedoman, dengan tombol menuju langkah berikutnya. */
function AuthoringPanel() {
  const { me, org } = useAdmin();
  const guidelines = useApi<GuidelineSummary[]>("/admin/guidelines");
  const mine = (guidelines.data ?? []).filter((g) => hasRole(me, ["template_admin"], { type: g.scope_type, id: g.scope_id }, org));
  if (!guidelines.data) return null;
  return (
    <details open={mine.some((g) => !(g.progress?.templates ?? []).some((t) => t.status === "published"))} className="group rounded-xl border border-border bg-surface shadow-card">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-3.5 [&::-webkit-details-marker]:hidden">
        <span>
          <span className="font-medium">Menambah template baru</span>
          <span className="block text-sm text-muted">Template disusun dari peraturan resmi dalam 5 langkah. Ikuti tombol biru pada setiap pedoman.</span>
        </span>
        <span className="text-xs text-muted group-open:hidden">Tampilkan</span>
        <span className="hidden text-xs text-muted group-open:inline">Sembunyikan</span>
      </summary>
      <div className="space-y-3 border-t border-border px-5 py-4">
        {!mine.length ? (
          <Empty action={<Link href="/admin/guidelines?new=1" className="text-sm font-medium text-accent hover:underline">Buat pedoman pertama</Link>}>
            Mulai dari menu <b>Pedoman</b>: buat pedoman untuk fakultas/prodi Anda dan unggah PDF peraturannya.
          </Empty>
        ) : (
          mine.map((g) => (
            <div key={g.id} className="rounded-lg border border-border p-4">
              <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
                <Link href={`/admin/guidelines/${g.id}`} className="font-medium hover:text-accent">{g.title}</Link>
                <span className="text-xs text-muted">{SCOPE_LABEL[g.scope_type]} {scopeName(g.scope_type, g.scope_id, org)}</span>
              </div>
              <AuthoringSteps guideline={g} />
            </div>
          ))
        )}
        <p className="text-xs text-muted">
          Fakultas baru? Buat pedoman di menu <Link href="/admin/guidelines?new=1" className="text-accent hover:underline">Pedoman</Link> terlebih dahulu; pedoman itu akan muncul di sini.
        </p>
      </div>
    </details>
  );
}

function bumpMinor(v: string | undefined): string {
  const [a, b] = (v ?? "0.0.0").split(".").map(Number);
  return `${a}.${b + 1}.0`;
}

function NewVersionDialog({ template, onClose }: { template: Template | null; onClose: () => void }) {
  const router = useRouter();
  const [error, setError] = useState<string>();
  const versions = template?.versions ?? [];
  const latest = versions[versions.length - 1];
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      const d = await api<VersionDetail>(`/admin/templates/${template!.id}/versions`, {
        method: "POST",
        body: JSON.stringify({ version: f.get("version"), based_on_version_id: f.get("based_on") || null }),
      });
      onClose();
      router.push(`/admin/template-versions/${d.version.id}`);
    } catch (err) {
      setError(errorMessage(err));
    }
  }
  return (
    <Dialog open={!!template} onClose={onClose} title={`Versi baru — ${template?.code ?? ""}`}>
      {template && (
        <form onSubmit={submit} className="space-y-3">
          <Field label="Nomor versi" hint="semver, mis. 0.2.0">
            <input name="version" required pattern="\d+\.\d+\.\d+" defaultValue={bumpMinor(latest?.version)} className={inputClass} />
          </Field>
          <Field label="Salin dari">
            <select name="based_on" defaultValue={latest?.id} className={inputClass}>
              {[...versions].reverse().map((v) => (
                <option key={v.id} value={v.id}>v{v.version} ({VERSION_STATUS[v.status].label})</option>
              ))}
            </select>
          </Field>
          <p className="text-xs text-muted">Aturan, struktur, dan induk disalin ke draft baru; nilai aturan disinkronkan dengan pedoman terkini.</p>
          <ErrorBox>{error}</ErrorBox>
          <div className="flex justify-end gap-2">
            <Button onClick={onClose}>Batal</Button>
            <Button type="submit" variant="primary">Buat draft</Button>
          </div>
        </form>
      )}
    </Dialog>
  );
}

function ImportDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const router = useRouter();
  const { me, org } = useAdmin();
  const [text, setText] = useState("");
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const scopes: { key: string; label: string; t: ScopeType; id: string | null }[] = [
    { key: "global:", label: "Global", t: "global" as const, id: null },
    ...(org?.universities.map((u) => ({ key: `university:${u.id}`, label: `Universitas — ${u.name}`, t: "university" as const, id: u.id })) ?? []),
    ...(org?.faculties.map((f) => ({ key: `faculty:${f.id}`, label: `Fakultas — ${f.name}`, t: "faculty" as const, id: f.id })) ?? []),
    ...(org?.study_programs.map((s) => ({ key: `study_program:${s.id}`, label: `Prodi — ${s.name}`, t: "study_program" as const, id: s.id })) ?? []),
  ].filter((s) => hasRole(me, ["template_admin"], { type: s.t, id: s.id }, org));

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const [scope_type, scope_id] = String(f.get("scope")).split(":");
    let snapshot: unknown;
    try {
      snapshot = JSON.parse(text);
    } catch {
      setError("Isi bukan JSON yang valid.");
      return;
    }
    setBusy(true);
    setError(undefined);
    try {
      const d = await api<VersionDetail>("/admin/templates/import", {
        method: "POST",
        body: JSON.stringify({ scope_type, scope_id: scope_id || null, is_base: f.get("is_base") === "on", snapshot }),
      });
      onClose();
      router.push(`/admin/template-versions/${d.version.id}`);
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} title="Impor template (template.schema.json)" wide>
      <form onSubmit={submit} className="space-y-3">
        <p className="text-sm text-muted">
          Setiap aturan yang punya <code>source.guideline_rule_id</code> ditautkan ke aturan pedoman dengan kode itu, dan nilainya harus sama persis.
          Nilai tanpa sumber hanya diizinkan untuk template DUMMY.
        </p>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Scope template">
            <select name="scope" className={inputClass} required>
              {scopes.map((s) => <option key={s.key} value={s.key}>{s.label}</option>)}
            </select>
          </Field>
          <label className="flex items-end gap-2 pb-2 text-sm">
            <input type="checkbox" name="is_base" /> Base template (dapat diwarisi)
          </label>
        </div>
        <Field label="File JSON">
          <input
            type="file"
            accept="application/json,.json"
            className="text-sm"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (file) setText(await file.text());
            }}
          />
        </Field>
        <Field label="atau tempel isi JSON">
          <textarea rows={8} className={`${inputClass} font-mono text-xs`} value={text} onChange={(e) => setText(e.target.value)} />
        </Field>
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={busy || !text || !scopes.length}>Impor</Button>
        </div>
      </form>
    </Dialog>
  );
}
