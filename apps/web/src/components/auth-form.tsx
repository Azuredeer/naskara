"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { ApiError, api, type Me } from "@/lib/api";
import { ProgramPicker } from "./program-picker";

type Field = { name: string; label: string; type?: string; autoComplete?: string; required?: boolean; hint?: string };

const FIELDS: Record<"login" | "register", Field[]> = {
  login: [
    { name: "email", label: "Email", type: "email", autoComplete: "email", required: true },
    { name: "password", label: "Password", type: "password", autoComplete: "current-password", required: true },
  ],
  register: [
    { name: "display_name", label: "Nama lengkap", autoComplete: "name", required: true },
    { name: "email", label: "Email", type: "email", autoComplete: "email", required: true },
    { name: "student_id", label: "NPM", hint: "Opsional" },
    { name: "password", label: "Password", type: "password", autoComplete: "new-password", required: true, hint: "Minimal 10 karakter" },
  ],
};

// Hanya path internal; mencegah open redirect lewat ?next=https://...
function safeNext(next: string | null): string {
  return next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard";
}

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const params = useSearchParams();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setPending(true);
    const body = Object.fromEntries(
      [...new FormData(e.currentTarget).entries()].filter(([, v]) => String(v).trim() !== ""),
    );
    try {
      const me = await api<Me>(`/auth/${mode}`, { method: "POST", body: JSON.stringify(body) });
      // Navigasi penuh (bukan router.replace + router.refresh): server merender dengan cookie sesi baru dan
      // cache router milik sesi sebelumnya terbuang; tidak ada refresh yang dapat menimpa navigasi.
      window.location.replace(me.user.must_change_password ? "/change-password" : safeNext(params.get("next")));
    } catch (err) {
      if (err instanceof ApiError && err.body.code === "validation_error") {
        setError("Periksa kembali isian formulir.");
      } else {
        setError(err instanceof ApiError ? err.body.message : "Tidak dapat terhubung ke server.");
      }
      setPending(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="space-y-4" noValidate={false}>
      {FIELDS[mode].map((f) => (
        <label key={f.name} className="block">
          <span className="flex justify-between text-sm font-medium">
            {f.label}
            {f.hint && <span className="font-normal text-muted">{f.hint}</span>}
          </span>
          <input
            name={f.name}
            type={f.type ?? "text"}
            autoComplete={f.autoComplete}
            required={f.required}
            minLength={f.name === "password" && mode === "register" ? 10 : undefined}
            className="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
        </label>
      ))}
      {mode === "register" && (
        <div className="block">
          <span className="flex justify-between text-sm font-medium">
            Program studi
            <span className="font-normal text-muted">Opsional, dapat dipilih nanti</span>
          </span>
          <div className="mt-1"><ProgramPicker /></div>
        </div>
      )}
      {error && (
        <p role="alert" className="rounded-md border border-danger/30 bg-danger/5 px-3 py-2 text-sm text-danger">
          {error}
        </p>
      )}
      <button
        type="submit"
        disabled={pending}
        className="w-full rounded-md bg-accent px-4 py-2 font-medium text-white hover:opacity-90 disabled:opacity-60"
      >
        {pending ? "Memproses…" : mode === "login" ? "Masuk" : "Daftar"}
      </button>
      <p className="text-center text-sm text-muted">
        {mode === "login" ? (
          <>
            <Link href="/forgot-password" className="text-accent underline">Lupa password?</Link>
            <span className="mx-2" aria-hidden>·</span>
            Belum punya akun? <Link href="/register" className="text-accent underline">Daftar</Link>
          </>
        ) : (
          <>Sudah punya akun? <Link href="/login" className="text-accent underline">Masuk</Link></>
        )}
      </p>
    </form>
  );
}
