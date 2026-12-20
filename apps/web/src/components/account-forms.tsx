"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { PasswordInput } from "./password-input";

const input =
  "mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 outline-none focus:border-accent focus:ring-2 focus:ring-accent/20";
const passwordInput = input.replace("mt-1 ", "");
const primary = "w-full rounded-md bg-accent px-4 py-2 font-medium text-white hover:opacity-90 disabled:opacity-60";

type Options = { password_reset_email: boolean; password_min_length: number };

function message(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.body.code === "validation_error") return "Periksa kembali isian formulir.";
    return err.body.message;
  }
  return "Tidak dapat terhubung ke server.";
}

function Alert({ children, tone = "danger" }: { children: React.ReactNode; tone?: "danger" | "ok" }) {
  const cls = tone === "ok" ? "border-emerald-200 bg-emerald-50 text-emerald-900" : "border-danger/30 bg-danger/5 text-danger";
  return <p role={tone === "ok" ? "status" : "alert"} className={`rounded-md border px-3 py-2 text-sm ${cls}`}>{children}</p>;
}

/** Password baru + konfirmasi, dengan pemeriksaan sederhana di klien (aturan sebenarnya di server). */
function NewPasswordFields({ minLength, label = "Password baru" }: { minLength: number; label?: string }) {
  return (
    <>
      <label className="block">
        <span className="flex justify-between text-sm font-medium">{label}<span className="font-normal text-muted">Minimal {minLength} karakter</span></span>
        <div className="mt-1"><PasswordInput name="new_password" autoComplete="new-password" required minLength={minLength} className={passwordInput} /></div>
      </label>
      <label className="block">
        <span className="text-sm font-medium">Ulangi password baru</span>
        <div className="mt-1"><PasswordInput name="confirm_password" autoComplete="new-password" required minLength={minLength} className={passwordInput} /></div>
      </label>
    </>
  );
}

function readNewPassword(form: HTMLFormElement): string | { error: string } {
  const f = new FormData(form);
  const pw = String(f.get("new_password") ?? "");
  if (pw !== String(f.get("confirm_password") ?? "")) return { error: "Kedua password baru tidak sama." };
  return pw;
}

export function ForgotPasswordForm() {
  const options = useApi<Options>("/auth/options");
  const [sent, setSent] = useState<string>();
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);

  if (options.data && !options.data.password_reset_email) {
    return (
      <div className="space-y-4 text-sm">
        <p>Reset password lewat email belum tersedia. Hubungi admin aplikasi untuk mendapatkan password sementara.</p>
        <Link href="/login" className="text-accent underline">Kembali ke halaman masuk</Link>
      </div>
    );
  }
  if (sent) {
    return (
      <div className="space-y-4 text-sm">
        <Alert tone="ok">{sent}</Alert>
        <p className="text-muted">Tautan berlaku 30 menit dan hanya dapat dipakai sekali.</p>
        <Link href="/login" className="text-accent underline">Kembali ke halaman masuk</Link>
      </div>
    );
  }
  return (
    <form
      className="space-y-4"
      onSubmit={async (e) => {
        e.preventDefault();
        setPending(true);
        setError(undefined);
        try {
          const email = String(new FormData(e.currentTarget).get("email") ?? "").trim();
          const r = await api<{ message: string }>("/auth/password-reset", { method: "POST", body: JSON.stringify({ email }) });
          setSent(r.message);
        } catch (err) {
          setError(message(err));
        } finally {
          setPending(false);
        }
      }}
    >
      <p className="text-sm text-muted">Masukkan email akun Anda. Kami akan mengirim tautan untuk mengatur password baru.</p>
      <label className="block">
        <span className="text-sm font-medium">Email</span>
        <input name="email" type="email" autoComplete="email" required className={input} />
      </label>
      {error && <Alert>{error}</Alert>}
      <button type="submit" disabled={pending} className={primary}>{pending ? "Mengirim…" : "Kirim tautan reset"}</button>
      <p className="text-center text-sm text-muted"><Link href="/login" className="text-accent underline">Kembali ke halaman masuk</Link></p>
    </form>
  );
}

export function ResetPasswordForm() {
  const options = useApi<Options>("/auth/options");
  const [token, setToken] = useState<string | null>();
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);

  // Token ada di fragmen URL (#token=…): tidak pernah terkirim ke server web. Hapus dari address bar
  // setelah dibaca agar tidak tersimpan di riwayat/terlihat saat berbagi layar.
  useEffect(() => {
    const read = (initial: boolean) => {
      const t = new URLSearchParams(window.location.hash.slice(1)).get("token");
      if (t) history.replaceState(null, "", window.location.pathname);
      if (!initial && !t) return; // hash dihapus oleh replaceState di atas: abaikan
      setToken(t);
      setDone(false);
      setError(undefined);
    };
    read(true);
    // Tautan lain dibuka/ditempel di tab yang sama: hanya fragmen yang berubah (tanpa muat ulang halaman).
    const onHash = () => read(false);
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  if (token === undefined) return null;
  if (done) {
    return (
      <div className="space-y-4 text-sm">
        <Alert tone="ok">Password berhasil diganti. Silakan masuk dengan password baru.</Alert>
        <Link href="/login" className="flex h-11 w-full items-center justify-center rounded-md bg-accent px-4 font-medium text-white shadow-card hover:bg-accent-hover">Masuk</Link>
      </div>
    );
  }
  if (!token) {
    return (
      <div className="space-y-4 text-sm">
        <Alert>Tautan reset tidak lengkap. Buka tautan dari email Anda, atau minta tautan baru.</Alert>
        <Link href="/forgot-password" className="text-accent underline">Minta tautan baru</Link>
      </div>
    );
  }
  return (
    <form
      className="space-y-4"
      onSubmit={async (e) => {
        e.preventDefault();
        const pw = readNewPassword(e.currentTarget);
        if (typeof pw !== "string") return setError(pw.error);
        setPending(true);
        setError(undefined);
        try {
          await api("/auth/password-reset/confirm", { method: "POST", body: JSON.stringify({ token, new_password: pw }) });
          setDone(true);
        } catch (err) {
          setError(message(err));
        } finally {
          setPending(false);
        }
      }}
    >
      <NewPasswordFields minLength={options.data?.password_min_length ?? 10} />
      {error && (
        <Alert>
          {error}{" "}
          {error.includes("kedaluwarsa") && <Link href="/forgot-password" className="underline">Minta tautan baru</Link>}
        </Alert>
      )}
      <button type="submit" disabled={pending} className={primary}>{pending ? "Menyimpan…" : "Simpan password baru"}</button>
    </form>
  );
}

export function ChangePasswordForm({ forced }: { forced: boolean }) {
  const options = useApi<Options>("/auth/options");
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);
  const [done, setDone] = useState(false);

  if (done) {
    return (
      <div className="space-y-4 text-sm">
        <Alert tone="ok">Password berhasil diganti. Sesi di perangkat lain telah dikeluarkan.</Alert>
        <a href="/dashboard" className="flex h-11 w-full items-center justify-center rounded-md bg-accent px-4 font-medium text-white shadow-card hover:bg-accent-hover">Lanjut ke Dashboard</a>
      </div>
    );
  }
  return (
    <form
      className="space-y-4"
      onSubmit={async (e) => {
        e.preventDefault();
        const form = e.currentTarget;
        const pw = readNewPassword(form);
        if (typeof pw !== "string") return setError(pw.error);
        setPending(true);
        setError(undefined);
        try {
          const current = String(new FormData(form).get("current_password") ?? "");
          await api("/auth/change-password", { method: "POST", body: JSON.stringify({ current_password: current, new_password: pw }) });
          setDone(true);
        } catch (err) {
          setError(message(err));
        } finally {
          setPending(false);
        }
      }}
    >
      {forced && <Alert>Admin telah mereset password Anda. Ganti password sementara sebelum melanjutkan.</Alert>}
      <label className="block">
        <span className="text-sm font-medium">{forced ? "Password sementara" : "Password saat ini"}</span>
        <div className="mt-1"><PasswordInput name="current_password" autoComplete="current-password" required className={passwordInput} /></div>
      </label>
      <NewPasswordFields minLength={options.data?.password_min_length ?? 10} />
      {error && <Alert>{error}</Alert>}
      <button type="submit" disabled={pending} className={primary}>{pending ? "Menyimpan…" : "Ganti password"}</button>
    </form>
  );
}
