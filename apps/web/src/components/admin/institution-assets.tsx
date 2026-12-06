"use client";

import { useState } from "react";
import { hasRole, scopeName } from "@/lib/access";
import { api } from "@/lib/api";
import { formatDate, SCOPE_LABEL } from "@/lib/format";
import type { ScopeType } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Button, Card, Empty, ErrorBox, Field, inputClass, Loading } from "../ui";
import { useAdmin } from "./admin-context";

type Asset = {
  id: string;
  scope_type: ScopeType;
  scope_id: string | null;
  asset_key: string;
  mime_type: string;
  size_bytes: number;
  original_filename: string | null;
  created_at: string;
};

const KEYS = [{ key: "usk-logo", label: "Logo (halaman judul & pengesahan)" }];

export function InstitutionAssets() {
  const { me, org } = useAdmin();
  const assets = useApi<Asset[]>("/admin/institution-assets");
  const [error, setError] = useState<string>();
  const [msg, setMsg] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [version, setVersion] = useState(0); // paksa muat ulang gambar setelah diganti

  const scopes = [
    ...(org?.universities.map((u) => ({ key: `university:${u.id}`, label: `Universitas — ${u.name}`, t: "university" as const, id: u.id })) ?? []),
    ...(org?.faculties.map((f) => ({ key: `faculty:${f.id}`, label: `Fakultas — ${f.name}`, t: "faculty" as const, id: f.id })) ?? []),
    ...(org?.study_programs.map((s) => ({ key: `study_program:${s.id}`, label: `Prodi — ${s.name}`, t: "study_program" as const, id: s.id })) ?? []),
  ].filter((s) => hasRole(me, ["template_admin"], { type: s.t, id: s.id }, org));

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    const [scope_type, scope_id] = String(f.get("scope")).split(":");
    const body = new FormData();
    body.append("asset_key", String(f.get("asset_key")));
    body.append("scope_type", scope_type);
    if (scope_id) body.append("scope_id", scope_id);
    body.append("file", f.get("file") as File);
    setBusy(true);
    setError(undefined);
    setMsg(undefined);
    try {
      await api("/admin/institution-assets", { method: "POST", body });
      form.reset();
      setMsg("Aset tersimpan. Render berikutnya memakai file ini.");
      setVersion((v) => v + 1);
      assets.reload();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-[1.75rem] font-semibold leading-tight">Aset institusi</h1>
        <p className="mt-1 text-sm text-muted">
          Logo yang dicetak di halaman judul. Render memakai aset dari scope paling spesifik (prodi → fakultas → universitas).
          Gunakan file resmi beresolusi tinggi (disarankan ≥ 600 px).
        </p>
      </div>
      <ErrorBox>{error || (assets.error && errorMessage(assets.error))}</ErrorBox>
      {msg && <p className="text-sm text-emerald-700">{msg}</p>}
      {assets.loading && !assets.data ? (
        <Loading />
      ) : !assets.data?.length ? (
        <Empty>Belum ada aset.</Empty>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {assets.data.map((a) => (
            <li key={a.id} className="rounded-lg border border-border bg-surface p-3">
              {/* eslint-disable-next-line @next/next/no-img-element -- file privat dari API */}
              <img src={`/api/v1/admin/institution-assets/${a.id}/file?v=${version}`} alt={a.asset_key} className="mx-auto h-28 object-contain" />
              <p className="mt-2 font-mono text-xs">{a.asset_key}</p>
              <p className="text-xs text-muted">
                {SCOPE_LABEL[a.scope_type]}: {scopeName(a.scope_type, a.scope_id, org)} · {Math.round(a.size_bytes / 1024)} KB · {formatDate(a.created_at)}
              </p>
            </li>
          ))}
        </ul>
      )}
      {scopes.length > 0 && (
        <Card title="Unggah / ganti aset">
          <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
            <Field label="Jenis aset">
              <select name="asset_key" className={inputClass}>
                {KEYS.map((k) => <option key={k.key} value={k.key}>{k.label}</option>)}
              </select>
            </Field>
            <Field label="Berlaku untuk">
              <select name="scope" className={inputClass}>
                {scopes.map((s) => <option key={s.key} value={s.key}>{s.label}</option>)}
              </select>
            </Field>
            <Field label="File (PNG/JPEG)">
              <input name="file" type="file" accept="image/png,image/jpeg" required className="text-sm" />
            </Field>
            <div className="flex items-end justify-end">
              <Button type="submit" variant="primary" disabled={busy}>{busy ? "Mengunggah…" : "Simpan"}</Button>
            </div>
          </form>
        </Card>
      )}
    </div>
  );
}
