"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { GoogleMark } from "./google-mark";
import { PasswordInput } from "./password-input";
import { useApi } from "@/lib/use-api";
import { ApiError, api, type Me } from "@/lib/api";
import { ProgramPicker } from "./program-picker";
import { ErrorBox, Spinner, inputClass } from "./ui";

type Field = { name: string; label: string; type?: string; autoComplete?: string; required?: boolean; hint?: string };

const FIELDS: Record<"login" | "register", Field[]> = {
  login: [
    { name: "email", label: "Email", type: "email", autoComplete: "email", required: true },
    { name: "password", label: "Password", type: "password", autoComplete: "current-password", required: true },
  ],
  register: [
    { name: "display_name", label: "Nama lengkap", autoComplete: "name", required: true },
    { name: "email", label: "Email", type: "email", autoComplete: "email", required: true },
    { name: "password", label: "Password", type: "password", autoComplete: "new-password", required: true, hint: "Minimal 10 karakter" },
  ],
};

// Hanya path internal; mencegah open redirect lewat ?next=https://...
function safeNext(next: string | null): string {
  return next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard";
}

// Pesan untuk ?error= dari callback Google (apps/api/app/modules/auth/router.py).
const GOOGLE_ERRORS: Record<string, string> = {
  google_cancelled: "Masuk dengan Google dibatalkan.",
  google_state: "Sesi masuk dengan Google kedaluwarsa. Silakan coba lagi.",
  google_unavailable: "Masuk dengan Google belum diaktifkan di server ini.",
  google_email_unverified: "Email akun Google ini belum terverifikasi.",
  google_unreachable: "Tidak dapat menghubungi Google. Coba lagi sebentar lagi.",
  email_domain_not_allowed: "Domain email ini tidak diizinkan mendaftar.",
  account_inactive: "Akun tidak aktif. Hubungi admin.",
  external_conflict: "Email ini sudah tertaut ke cara masuk lain.",
};

/** Tombol masuk dengan Google; hanya tampil bila server mengaktifkannya (GOOGLE_CLIENT_ID/SECRET). */
function GoogleButton({ mode, next }: { mode: "login" | "register"; next: string }) {
  const options = useApi<{ google_login?: boolean }>("/auth/options");
  if (!options.data?.google_login) return null;
  return (
    <>
      <a
        href={`/api/v1/auth/google/start?next=${encodeURIComponent(next)}`}
        className="flex h-11 w-full items-center justify-center gap-3 rounded-lg border border-border-strong bg-surface px-4 font-medium text-foreground shadow-card transition-colors hover:bg-[#faf9f6]"
      >
        <GoogleMark />
        {mode === "login" ? "Masuk dengan Google" : "Daftar dengan Google"}
      </a>
      <div className="flex items-center gap-3 text-xs text-muted" aria-hidden>
        <span className="h-px flex-1 bg-border" /> atau dengan email <span className="h-px flex-1 bg-border" />
      </div>
    </>
  );
}

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const params = useSearchParams();
  const [error, setError] = useState<string | null>(() => GOOGLE_ERRORS[params.get("error") ?? ""] ?? null);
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
      <GoogleButton mode={mode} next={safeNext(params.get("next"))} />
      {FIELDS[mode].map((f) => (
        <label key={f.name} className="block">
          <span className="flex justify-between text-sm font-medium">
            {f.label}
            {f.hint && <span className="font-normal text-muted">{f.hint}</span>}
          </span>
          {f.type === "password" ? (
            <div className="mt-1.5">
              <PasswordInput
                name={f.name}
                autoComplete={f.autoComplete}
                required={f.required}
                minLength={mode === "register" ? 10 : undefined}
                className={`${inputClass} h-11 text-[0.95rem]`}
              />
            </div>
          ) : (
            <input
              name={f.name}
              type={f.type ?? "text"}
              autoComplete={f.autoComplete}
              required={f.required}
              className={`mt-1.5 ${inputClass} h-11 text-[0.95rem]`}
            />
          )}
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
      <ErrorBox>{error}</ErrorBox>
      <button
        type="submit"
        disabled={pending}
        className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-accent px-4 font-medium text-white transition-colors hover:bg-accent-hover active:scale-[0.98] disabled:opacity-60"
      >
        {pending && <Spinner />}
        {pending ? "Memproses…" : mode === "login" ? "Masuk" : "Daftar"}
      </button>
      {mode === "login" ? (
        <div className="space-y-4 text-sm">
          <p className="text-right"><Link href="/forgot-password" className="font-medium text-accent hover:underline">Lupa password?</Link></p>
          <p className="border-t border-border pt-4 text-center text-muted">
            Belum punya akun? <Link href="/register" className="font-medium text-accent hover:underline">Daftar</Link>
          </p>
        </div>
      ) : (
        <p className="border-t border-border pt-4 text-center text-sm text-muted">
          Sudah punya akun? <Link href="/login" className="font-medium text-accent hover:underline">Masuk</Link>
        </p>
      )}
    </form>
  );
}
