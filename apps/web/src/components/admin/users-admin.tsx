"use client";

import { useState } from "react";
import { isSuperAdmin, scopeName } from "@/lib/access";
import { api, ROLE_LABELS, type Me, type Role } from "@/lib/api";
import { formatDate, SCOPE_LABEL } from "@/lib/format";
import type { ScopeType } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Dialog, Empty, ErrorBox, Field, inputBase, inputClass, Loading } from "../ui";
import { useAdmin } from "./admin-context";

type AdminUser = Me;

export function UsersAdmin() {
  const { me, org } = useAdmin();
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const users = useApi<AdminUser[]>(`/admin/users?limit=100${query ? `&q=${encodeURIComponent(query)}` : ""}`);
  const [granting, setGranting] = useState<AdminUser | null>(null);
  const [tempPassword, setTempPassword] = useState<{ user: AdminUser; password: string } | null>(null);
  const [error, setError] = useState<string>();

  if (!isSuperAdmin(me)) return <ErrorBox>Halaman ini khusus super admin.</ErrorBox>;

  async function revoke(u: AdminUser, r: Role) {
    if (!confirm(`Cabut peran ${ROLE_LABELS[r.role]} dari ${u.user.display_name}?`)) return;
    setError(undefined);
    try {
      await api(`/admin/role-assignments/${r.id}`, { method: "DELETE" });
      users.reload();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  async function resetPassword(u: AdminUser) {
    if (!confirm(`Reset password ${u.user.display_name}? Semua sesinya akan dikeluarkan dan ia wajib mengganti password sementara saat masuk.`)) return;
    setError(undefined);
    try {
      const r = await api<{ temporary_password: string }>(`/admin/users/${u.user.id}/reset-password`, { method: "POST" });
      setTempPassword({ user: u, password: r.temporary_password });
      users.reload();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-[1.75rem] font-semibold leading-tight">Pengguna & peran</h1>
        <p className="mt-1 text-sm text-muted">Peran berscope: peran di fakultas berlaku juga untuk prodi di bawahnya.</p>
      </div>
      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); setQuery(q.trim()); }}>
        <input className={`${inputBase} w-80`} placeholder="Cari nama atau email" value={q} onChange={(e) => setQ(e.target.value)} />
        <Button type="submit">Cari</Button>
      </form>
      <ErrorBox>{error || (users.error && errorMessage(users.error))}</ErrorBox>
      {users.loading && !users.data ? (
        <Loading />
      ) : !users.data?.length ? (
        <Empty>Tidak ada pengguna.</Empty>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-border bg-surface shadow-card">
          <table className="data-table w-full text-sm">
            <thead className="border-b border-border bg-background text-left text-xs uppercase tracking-wide text-muted">
              <tr>
                <th className="px-3 py-2">Pengguna</th>
                <th className="px-3 py-2">Peran</th>
                <th className="px-3 py-2">Login terakhir</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {users.data.map((u) => (
                <tr key={u.user.id} className="align-top">
                  <td className="px-3 py-2">
                    <p className="font-medium">{u.user.display_name}</p>
                    <p className="text-xs text-muted">{u.user.email}{u.user.student_id && ` · NPM ${u.user.student_id}`}</p>
                    {u.user.status !== "active" && <Badge tone="red">{u.user.status}</Badge>}
                    {u.user.must_change_password && <Badge tone="amber">Menunggu ganti password</Badge>}
                  </td>
                  <td className="px-3 py-2">
                    <div className="flex flex-wrap gap-1.5">
                      {u.roles.map((r) => (
                        <span key={r.id} className="inline-flex items-center gap-1 rounded-full border border-border bg-background px-2 py-0.5 text-xs">
                          {ROLE_LABELS[r.role]}
                          {r.scope_type !== "global" && <span className="text-muted">· {scopeName(r.scope_type, r.scope_id, org)}</span>}
                          {!(r.role === "super_admin" && u.user.id === me?.user.id) && (
                            <button type="button" aria-label={`Cabut ${ROLE_LABELS[r.role]}`} className="text-muted hover:text-danger" onClick={() => revoke(u, r)}>✕</button>
                          )}
                        </span>
                      ))}
                      {!u.roles.length && <span className="text-xs text-muted">—</span>}
                    </div>
                  </td>
                  <td className="px-3 py-2 text-xs text-muted">{formatDate(u.user.last_login_at, true)}</td>
                  <td className="px-3 py-2 text-right">
                    <div className="flex justify-end gap-1.5">
                      <Button size="sm" onClick={() => setGranting(u)}>Beri peran</Button>
                      {u.user.id !== me?.user.id && <Button size="sm" variant="ghost" onClick={() => resetPassword(u)}>Reset password</Button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Dialog open={!!tempPassword} onClose={() => setTempPassword(null)} title="Password sementara">
        {tempPassword && (
          <div className="space-y-3 text-sm">
            <p>Berikan password ini kepada <b>{tempPassword.user.user.display_name}</b> ({tempPassword.user.user.email}) lewat saluran pribadi. Password <b>hanya ditampilkan sekali</b> dan wajib diganti saat masuk.</p>
            <div className="flex items-center gap-2">
              <code aria-label="Password sementara" className="flex-1 rounded-md border border-border bg-background px-3 py-2 font-mono text-base tracking-wide">{tempPassword.password}</code>
              <Button size="sm" onClick={() => navigator.clipboard?.writeText(tempPassword.password)}>Salin</Button>
            </div>
            <div className="flex justify-end"><Button variant="primary" onClick={() => setTempPassword(null)}>Selesai</Button></div>
          </div>
        )}
      </Dialog>
      <GrantDialog user={granting} onClose={() => setGranting(null)} onDone={() => { setGranting(null); users.reload(); }} />
    </div>
  );
}

const SCOPED_ROLES: Role["role"][] = ["template_admin", "template_approver", "reviewer", "student", "super_admin"];

function GrantDialog({ user, onClose, onDone }: { user: AdminUser | null; onClose: () => void; onDone: () => void }) {
  const { org } = useAdmin();
  const [role, setRole] = useState<Role["role"]>("template_admin");
  const [scopeType, setScopeType] = useState<ScopeType>("faculty");
  const [error, setError] = useState<string>();
  const options =
    scopeType === "university" ? org?.universities : scopeType === "faculty" ? org?.faculties : scopeType === "study_program" ? org?.study_programs : [];
  const effectiveScope: ScopeType = role === "super_admin" ? "global" : scopeType;

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const scope_id = new FormData(e.currentTarget).get("scope_id");
    try {
      await api(`/admin/users/${user!.user.id}/roles`, {
        method: "POST",
        body: JSON.stringify({ role, scope_type: effectiveScope, scope_id: effectiveScope === "global" ? null : scope_id }),
      });
      onDone();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <Dialog open={!!user} onClose={onClose} title={`Beri peran — ${user?.user.display_name ?? ""}`}>
      <form onSubmit={submit} className="space-y-3">
        <Field label="Peran">
          <select className={inputClass} value={role} onChange={(e) => setRole(e.target.value as Role["role"])}>
            {SCOPED_ROLES.map((r) => <option key={r} value={r}>{ROLE_LABELS[r]}</option>)}
          </select>
        </Field>
        {role !== "super_admin" && (
          <div className="grid grid-cols-2 gap-3">
            <Field label="Tingkat">
              <select className={inputClass} value={scopeType} onChange={(e) => setScopeType(e.target.value as ScopeType)}>
                {(Object.keys(SCOPE_LABEL) as ScopeType[]).map((s) => <option key={s} value={s}>{SCOPE_LABEL[s]}</option>)}
              </select>
            </Field>
            {scopeType !== "global" && (
              <Field label={SCOPE_LABEL[scopeType]}>
                <select name="scope_id" required className={inputClass}>
                  {options?.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
                </select>
              </Field>
            )}
          </div>
        )}
        {role === "super_admin" && <p className="text-sm text-amber-800">Super admin berlaku global dan dapat mengelola seluruh sistem.</p>}
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary">Simpan</Button>
        </div>
      </form>
    </Dialog>
  );
}
