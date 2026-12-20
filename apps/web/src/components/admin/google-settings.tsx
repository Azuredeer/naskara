"use client";

import { Check, Copy, ExternalLink } from "lucide-react";
import { useState } from "react";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { errorMessage, invalidateApi, useApi } from "@/lib/use-api";
import { GoogleMark } from "../google-mark";
import { Badge, Button, Card, ErrorBox, Field, InfoBox, inputClass, Loading, PageHeader, SuccessBox } from "../ui";

type GoogleSettings = {
  enabled: boolean;
  source: "admin" | "server" | null;
  client_id: string | null;
  secret_hint: string | null;
  redirect_uri: string;
  javascript_origin: string;
  updated_at: string | null;
};

function CopyValue({ label, value }: { label: string; value: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="space-y-1">
      <p className="text-xs text-muted">{label}</p>
      <div className="flex items-center gap-2">
        <code className="min-w-0 flex-1 truncate rounded-md border border-border bg-subtle px-2.5 py-1.5 font-mono text-xs">{value}</code>
        <Button
          size="sm"
          icon={copied ? Check : Copy}
          onClick={async () => {
            await navigator.clipboard.writeText(value);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          }}
        >
          {copied ? "Tersalin" : "Salin"}
        </Button>
      </div>
    </div>
  );
}

/** Admin → Pengaturan: aktifkan "Masuk/Daftar dengan Google" cukup dengan menempelkan Client ID & Secret. */
export function GoogleSettingsPage() {
  const s = useApi<GoogleSettings>("/admin/settings/google");
  const [clientId, setClientId] = useState<string>();
  const [secret, setSecret] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [saved, setSaved] = useState<string>();

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    setSaved(undefined);
    try {
      await api("/admin/settings/google", {
        method: "PUT",
        body: JSON.stringify({ client_id: (clientId ?? s.data?.client_id ?? "").trim(), client_secret: secret.trim() || null }),
      });
      setSecret("");
      setSaved("Tersimpan. Tombol \"Masuk dengan Google\" dan \"Daftar dengan Google\" sekarang tampil di halaman masuk dan daftar.");
      invalidateApi("/auth/options");
      s.reload();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function disable() {
    if (!confirm("Matikan masuk dengan Google? Pengguna yang mendaftar lewat Google perlu memakai Lupa password untuk masuk dengan email.")) return;
    setBusy(true);
    try {
      await api("/admin/settings/google", { method: "DELETE" });
      setClientId("");
      setSaved(undefined);
      invalidateApi("/auth/options");
      s.reload();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (s.error) return <ErrorBox>{errorMessage(s.error)}</ErrorBox>;
  if (!s.data) return <Loading />;
  const d = s.data;
  const fromServer = d.source === "server";

  return (
    <div className="max-w-3xl space-y-6">
      <PageHeader title="Pengaturan" description="Pengaturan sistem yang berlaku untuk semua pengguna. Hanya super admin yang dapat mengubahnya." />

      <Card
        title={<span className="flex items-center gap-2"><GoogleMark className="size-4" /> Masuk & daftar dengan Google</span>}
        actions={d.enabled ? <Badge tone="green">Aktif</Badge> : <Badge>Belum aktif</Badge>}
      >
        <div className="space-y-5 p-5">
          <p className="text-sm text-muted">
            Setelah aktif, mahasiswa cukup menekan <b className="text-foreground">Daftar dengan Google</b>: akun Naskara dibuat otomatis dari nama dan email
            Google yang sudah terverifikasi, tanpa membuat password. Pengguna yang sudah punya akun dengan email yang sama langsung ditautkan.
          </p>

          {d.enabled && (
            <SuccessBox>
              Aktif {fromServer ? "dari pengaturan server (GOOGLE_CLIENT_ID)" : `sejak ${d.updated_at ? formatDate(d.updated_at, true) : "-"}`}.
              Client ID <span className="font-mono text-xs">{d.client_id}</span>
              {d.secret_hint && <> · secret <span className="font-mono text-xs">{d.secret_hint}</span></>}
            </SuccessBox>
          )}

          <ol className="space-y-4 text-sm">
            <li className="flex gap-3">
              <Step n={1} />
              <div className="min-w-0 flex-1 space-y-1">
                <p className="font-medium">Buka Google Cloud Console → Credentials</p>
                <p className="text-muted">Masuk dengan akun Google kampus, buat project (mis. &quot;Naskara&quot;), lalu isi <b>OAuth consent screen</b>: tipe <b>External</b>, nama aplikasi, dan email kontak.</p>
                <a href="https://console.cloud.google.com/apis/credentials" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-accent hover:underline">
                  console.cloud.google.com/apis/credentials <ExternalLink aria-hidden className="size-3.5" />
                </a>
              </div>
            </li>
            <li className="flex gap-3">
              <Step n={2} />
              <div className="min-w-0 flex-1 space-y-2">
                <p className="font-medium">Buat <b>OAuth client ID</b> bertipe <b>Web application</b>, lalu salin dua alamat ini</p>
                <CopyValue label="Authorized JavaScript origins" value={d.javascript_origin} />
                <CopyValue label="Authorized redirect URIs" value={d.redirect_uri} />
                {d.javascript_origin.startsWith("http://") && !d.javascript_origin.includes("localhost") && (
                  <InfoBox>Google hanya menerima alamat <b>https://</b> (kecuali localhost). Atur PUBLIC_BASE_URL server ke alamat https sebelum melanjutkan.</InfoBox>
                )}
              </div>
            </li>
            <li className="flex gap-3">
              <Step n={3} />
              <div className="min-w-0 flex-1">
                <p className="font-medium">Tempel Client ID dan Client secret yang diberikan Google</p>
                <form onSubmit={save} className="mt-2 space-y-3">
                  <Field label="Client ID" hint="berakhiran .apps.googleusercontent.com">
                    <input
                      required
                      className={`${inputClass} font-mono text-xs`}
                      value={clientId ?? d.client_id ?? ""}
                      onChange={(e) => setClientId(e.target.value)}
                      placeholder="123456789012-abc….apps.googleusercontent.com"
                      autoComplete="off"
                      spellCheck={false}
                    />
                  </Field>
                  <Field label="Client secret" hint={d.secret_hint && d.source === "admin" ? "kosongkan bila tidak diganti" : "diawali GOCSPX-"}>
                    <input
                      type="password"
                      className={`${inputClass} font-mono text-xs`}
                      value={secret}
                      onChange={(e) => setSecret(e.target.value)}
                      required={d.source !== "admin"}
                      autoComplete="off"
                      spellCheck={false}
                    />
                  </Field>
                  <p className="text-xs text-muted">Secret disimpan terenkripsi di database dan tidak pernah ditampilkan lagi.</p>
                  <ErrorBox>{error}</ErrorBox>
                  {saved && <SuccessBox>{saved}</SuccessBox>}
                  <div className="flex flex-wrap gap-2">
                    <Button type="submit" variant="primary" disabled={busy}>{busy ? "Menyimpan…" : d.source === "admin" ? "Simpan perubahan" : "Aktifkan"}</Button>
                    {d.source === "admin" && <Button variant="danger" disabled={busy} onClick={disable}>Matikan</Button>}
                    {d.enabled && <a href="/login" target="_blank" rel="noreferrer" className="inline-flex h-9 items-center gap-1 px-2 text-sm text-accent hover:underline">Lihat halaman masuk <ExternalLink aria-hidden className="size-3.5" /></a>}
                  </div>
                  {fromServer && <p className="text-xs text-muted">Nilai yang disimpan di sini menggantikan pengaturan server.</p>}
                </form>
              </div>
            </li>
          </ol>
        </div>
      </Card>
    </div>
  );
}

function Step({ n }: { n: number }) {
  return <span className="grid size-6 shrink-0 place-items-center rounded-full border border-border bg-surface text-xs font-medium tabular-nums">{n}</span>;
}
