"use client";

import { useState } from "react";
import { isSuperAdmin } from "@/lib/access";
import { api } from "@/lib/api";
import { errorMessage } from "@/lib/use-api";
import { Badge, Button, Card, Empty, ErrorBox, Field, inputClass, Loading } from "../ui";
import { useAdmin } from "./admin-context";

type Kind = "universities" | "faculties" | "departments" | "study-programs";

export function OrgAdmin() {
  const { me, org, reloadOrg } = useAdmin();
  const [error, setError] = useState<string>();
  const [msg, setMsg] = useState<string>();
  if (!isSuperAdmin(me)) return <ErrorBox>Halaman ini khusus super admin.</ErrorBox>;
  if (!org) return <Loading />;

  async function create(kind: Kind, form: HTMLFormElement) {
    const f = new FormData(form);
    const body = Object.fromEntries([...f.entries()].map(([k, v]) => [k, String(v).trim() || null]));
    setError(undefined);
    setMsg(undefined);
    try {
      await api(`/admin/${kind}`, { method: "POST", body: JSON.stringify(body) });
      form.reset();
      setMsg(`${body.name} ditambahkan.`);
      reloadOrg();
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  const onSubmit = (kind: Kind) => (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    void create(kind, e.currentTarget);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-[1.75rem] font-semibold leading-tight">Organisasi</h1>
        <p className="mt-1 text-sm text-muted">Universitas → fakultas → departemen → prodi. Scope pedoman, template, dan peran mengikuti struktur ini.</p>
      </div>
      {msg && <p className="text-sm text-emerald-700">{msg}</p>}
      <ErrorBox>{error}</ErrorBox>

      <Card title="Struktur saat ini">
        {!org.universities.length ? (
          <Empty>Belum ada data. Jalankan <code>python -m app.cli seed-org</code> atau tambahkan di bawah.</Empty>
        ) : (
          <ul className="space-y-3 text-sm">
            {org.universities.map((u) => (
              <li key={u.id}>
                <p className="font-medium">{u.name} <span className="font-mono text-xs text-muted">{u.code}</span></p>
                <ul className="mt-1 space-y-2 border-l border-border pl-4">
                  {org.faculties.filter((f) => f.university_id === u.id).map((f) => (
                    <li key={f.id}>
                      <p>{f.name} <span className="font-mono text-xs text-muted">{f.code}</span></p>
                      <ul className="mt-1 space-y-1 border-l border-border pl-4 text-muted">
                        {org.departments.filter((d) => d.faculty_id === f.id).map((d) => (
                          <li key={d.id}>Departemen {d.name}</li>
                        ))}
                        {org.study_programs.filter((s) => s.faculty_id === f.id).map((s) => (
                          <li key={s.id} className="flex items-center gap-2">
                            Prodi {s.name} <Badge>{s.degree_level}</Badge>
                            {s.department_id && <span className="text-xs">({org.departments.find((d) => d.id === s.department_id)?.name})</span>}
                          </li>
                        ))}
                        {!org.departments.some((d) => d.faculty_id === f.id) && !org.study_programs.some((s) => s.faculty_id === f.id) && (
                          <li className="text-xs">Belum ada departemen/prodi.</li>
                        )}
                      </ul>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Tambah universitas">
          <form onSubmit={onSubmit("universities")} className="space-y-3">
            <div className="grid grid-cols-3 gap-3">
              <Field label="Kode"><input name="code" required className={inputClass} /></Field>
              <div className="col-span-2"><Field label="Nama"><input name="name" required className={inputClass} /></Field></div>
            </div>
            <Button type="submit">Tambah</Button>
          </form>
        </Card>
        <Card title="Tambah fakultas">
          <form onSubmit={onSubmit("faculties")} className="space-y-3">
            <Field label="Universitas">
              <select name="university_id" required className={inputClass}>
                {org.universities.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
              </select>
            </Field>
            <div className="grid grid-cols-3 gap-3">
              <Field label="Kode"><input name="code" required className={inputClass} /></Field>
              <div className="col-span-2"><Field label="Nama"><input name="name" required className={inputClass} /></Field></div>
            </div>
            <Button type="submit" disabled={!org.universities.length}>Tambah</Button>
          </form>
        </Card>
        <Card title="Tambah departemen">
          <form onSubmit={onSubmit("departments")} className="space-y-3">
            <Field label="Fakultas">
              <select name="faculty_id" required className={inputClass}>
                {org.faculties.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
            </Field>
            <div className="grid grid-cols-3 gap-3">
              <Field label="Kode"><input name="code" required className={inputClass} /></Field>
              <div className="col-span-2"><Field label="Nama"><input name="name" required className={inputClass} /></Field></div>
            </div>
            <Button type="submit" disabled={!org.faculties.length}>Tambah</Button>
          </form>
        </Card>
        <Card title="Tambah prodi">
          <form onSubmit={onSubmit("study-programs")} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <Field label="Fakultas">
                <select name="faculty_id" required className={inputClass}>
                  {org.faculties.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                </select>
              </Field>
              <Field label="Departemen" hint="opsional">
                <select name="department_id" className={inputClass}>
                  <option value="">—</option>
                  {org.departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              </Field>
            </div>
            <div className="grid grid-cols-3 gap-3">
              <Field label="Kode"><input name="code" required className={inputClass} /></Field>
              <div className="col-span-2"><Field label="Nama"><input name="name" required className={inputClass} /></Field></div>
            </div>
            <div className="grid grid-cols-3 gap-3">
              <Field label="Jenjang">
                <select name="degree_level" className={inputClass} defaultValue="S1">
                  {["D3", "S1", "S2", "S3"].map((d) => <option key={d}>{d}</option>)}
                </select>
              </Field>
              <div className="col-span-2">
                <Field label="Gelar" hint="dipakai di halaman judul"><input name="degree_title" placeholder="mis. Sarjana Sains" className={inputClass} /></Field>
              </div>
            </div>
            <Button type="submit" disabled={!org.faculties.length}>Tambah</Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
