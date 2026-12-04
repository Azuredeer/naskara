import type { Metadata } from "next";
import { Suspense } from "react";
import { AppHeader, HeaderShell } from "@/components/app-header";
import { ROLE_LABELS } from "@/lib/api";
import { requireMe } from "@/lib/session";

export const metadata: Metadata = { title: "Dashboard" };

export default function DashboardPage() {
  return (
    <div className="flex flex-1 flex-col">
      <HeaderShell>
        <Suspense fallback={<span className="h-8 w-40" />}>
          <AppHeader />
        </Suspense>
      </HeaderShell>
      <main className="mx-auto w-full max-w-5xl flex-1 px-6 py-10">
        <Suspense fallback={<p className="text-muted">Memuat…</p>}>
          <Overview />
        </Suspense>
      </main>
    </div>
  );
}

async function Overview() {
  const { user, roles } = await requireMe();
  return (
    <>
      <h1 className="text-2xl font-semibold">Halo, {user.display_name}</h1>
      <p className="mt-1 text-muted">
        {user.email}
        {user.student_id && <> · NPM {user.student_id}</>}
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        {roles.map((r) => (
          <span key={r.id} className="rounded-full border border-border bg-surface px-3 py-0.5 text-xs">
            {ROLE_LABELS[r.role]}
            {r.scope_type !== "global" && ` · ${r.scope_type}`}
          </span>
        ))}
      </div>

      <section className="mt-10">
        <h2 className="text-lg font-semibold">Dokumen saya</h2>
        <div className="mt-3 rounded-lg border border-dashed border-border bg-surface px-6 py-10 text-center text-muted">
          Belum ada dokumen. Pembuatan dokumen dari template prodi tersedia setelah modul template (M3) dan
          editor (M4) selesai.
        </div>
      </section>
    </>
  );
}
