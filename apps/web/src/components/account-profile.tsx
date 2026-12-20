"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { GoogleMark } from "./google-mark";
import { api, type Me } from "@/lib/api";
import { errorMessage, useApi } from "@/lib/use-api";
import { ProgramPicker } from "./program-picker";
import { Button, ErrorBox, Field, inputClass, Loading } from "./ui";

/** Data diri & kampus pengguna. Prodi menentukan admin kampus mana yang dapat membantu dan melihat statistik. */
export function AccountProfile() {
  const me = useApi<Me>("/auth/me");
  const [error, setError] = useState<string>();
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [program, setProgram] = useState<string | null | undefined>(undefined);

  if (!me.data) return me.error ? <ErrorBox>{errorMessage(me.error)}</ErrorBox> : <Loading />;
  const u = me.data.user;

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(undefined);
    setSaved(false);
    try {
      await api("/auth/me/profile", {
        method: "PUT",
        body: JSON.stringify({
          display_name: String(f.get("display_name") ?? "").trim(),
          student_id: String(f.get("student_id") ?? "").trim() || null,
          study_program_id: program === undefined ? u.study_program_id : program,
        }),
      });
      setSaved(true);
      me.reload();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <form onSubmit={submit} className="space-y-4 rounded-lg border border-border bg-surface p-5">
        <h2 className="font-semibold">Data diri</h2>
        <Field label="Nama lengkap"><input name="display_name" required maxLength={200} defaultValue={u.display_name} className={inputClass} /></Field>
        <Field label="NPM / NIM" hint="opsional"><input name="student_id" maxLength={50} defaultValue={u.student_id ?? ""} className={inputClass} /></Field>
        <div>
          <p className="mb-1 text-sm font-medium">Program studi</p>
          <ProgramPicker key={u.study_program_id ?? "none"} name="study_program" value={u.study_program_id} onChange={setProgram} />
          <p className="mt-1 text-xs text-muted">Admin kampus Anda dapat membantu bila prodi terisi. Dokumen lama tetap tercatat di prodi saat dibuat.</p>
        </div>
        <p className="text-sm text-muted">Email: {u.email}</p>
        <ErrorBox>{error}</ErrorBox>
        {saved && <p role="status" className="text-sm text-emerald-700">Data diri tersimpan.</p>}
        <div className="flex justify-end"><Button type="submit" variant="primary" disabled={busy}>{busy ? "Menyimpan…" : "Simpan"}</Button></div>
      </form>
      <div className="flex items-center justify-between rounded-lg border border-border bg-surface p-5">
        <div>
          <h2 className="font-semibold">Password</h2>
          <p className="text-sm text-muted">Mengganti password mengeluarkan sesi di perangkat lain.</p>
        </div>
        <Link href="/change-password" className="text-sm text-accent underline">Ganti password</Link>
      </div>
      <GoogleLink linked={!!u.google_linked} hasPassword={u.has_password !== false} onChange={me.reload} />
    </div>
  );
}

// Hasil kembali dari Google (?google=…), lihat apps/api/app/modules/auth/router.py.
const GOOGLE_RESULT: Record<string, string> = {
  linked: "Akun Google terhubung. Anda kini bisa masuk dengan tombol Google.",
  google_in_use: "Akun Google itu sudah dipakai akun Naskara lain. Masuk dengan Google untuk membuka akun tersebut.",
  external_conflict: "Akun ini sudah tertaut ke cara masuk lain.",
  google_cancelled: "Menghubungkan dengan Google dibatalkan.",
  google_state: "Sesi menghubungkan kedaluwarsa. Coba lagi.",
  google_email_unverified: "Email akun Google itu belum terverifikasi.",
  unavailable: "Masuk dengan Google belum diaktifkan admin di server ini.",
};

/** Hubungkan akun ke Google agar bisa masuk tanpa password (alamat email Google boleh berbeda). */
function GoogleLink({ linked, hasPassword, onChange }: { linked: boolean; hasPassword: boolean; onChange: () => void }) {
  const params = useSearchParams();
  const options = useApi<{ google_login?: boolean }>("/auth/options");
  const result = params.get("google");
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  if (!options.data?.google_login && !linked) return null;

  async function unlink() {
    setBusy(true);
    setError(undefined);
    try {
      await api("/auth/google/unlink", { method: "POST" });
      onChange();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-3 rounded-lg border border-border bg-surface p-5">
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <GoogleMark className="mt-0.5 size-5 shrink-0" />
          <div>
            <h2 className="font-semibold">Masuk dengan Google</h2>
            <p className="text-sm text-muted">
              {linked ? "Terhubung. Anda bisa masuk dengan password atau tombol Google." : "Belum terhubung. Hubungkan agar bisa masuk dengan satu klik."}
            </p>
          </div>
        </div>
        {linked ? (
          <Button onClick={unlink} disabled={busy || !hasPassword} title={hasPassword ? undefined : "Atur password dulu lewat Lupa password"}>
            {busy ? "Melepas…" : "Lepas"}
          </Button>
        ) : (
          <a href="/api/v1/auth/google/start?link=1" className="inline-flex h-9 shrink-0 items-center rounded-md border border-border-strong bg-surface px-3 text-sm font-medium hover:bg-subtle">
            Hubungkan
          </a>
        )}
      </div>
      {result && GOOGLE_RESULT[result] && (
        <p role="status" className={result === "linked" ? "text-sm text-emerald-700" : "text-sm text-danger"}>{GOOGLE_RESULT[result]}</p>
      )}
      <ErrorBox>{error}</ErrorBox>
    </section>
  );
}
