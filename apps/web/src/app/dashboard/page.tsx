import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { AppHeader, HeaderShell } from "@/components/app-header";
import { DocumentList } from "@/components/documents/document-list";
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
      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-10">
        <Suspense fallback={<p className="text-muted">Memuat…</p>}>
          <Overview />
        </Suspense>
      </main>
    </div>
  );
}

async function Overview() {
  const { user, roles } = await requireMe();
  const firstName = user.display_name.split(/\s+/)[0];
  return (
    <div className="space-y-8">
      <div>
        <p className="text-sm text-muted">{greeting()}</p>
        <h1 className="font-display text-[1.9rem] font-semibold leading-tight">Halo, {firstName}</h1>
        <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-muted">
          <span>{user.email}</span>
          {user.student_id && <><span aria-hidden>·</span><span>NPM {user.student_id}</span></>}
          {roles.map((r) => (
            <span key={r.id} className="rounded-full bg-subtle px-2.5 py-0.5 text-xs font-medium text-muted ring-1 ring-inset ring-border">
              {ROLE_LABELS[r.role]}
              {r.scope_type !== "global" && ` · ${r.scope_type}`}
            </span>
          ))}
        </div>
      </div>

      {!user.study_program_id && roles.some((r) => r.role === "student") && (
        <p role="note" className="rounded-md border border-amber-200 bg-amber-50 px-4 py-2.5 text-sm text-amber-900">
          Program studi Anda belum diisi. <Link href="/account" className="font-medium underline">Lengkapi di halaman Akun</Link> agar
          admin kampus Anda dapat membantu.
        </p>
      )}

      <DocumentList />
    </div>
  );
}

// Zona waktu WIB (pengguna utama di Aceh); hanya untuk sapaan.
function greeting(): string {
  const h = Number(new Intl.DateTimeFormat("id-ID", { hour: "numeric", hour12: false, timeZone: "Asia/Jakarta" }).format(new Date()));
  return h < 11 ? "Selamat pagi" : h < 15 ? "Selamat siang" : h < 18 ? "Selamat sore" : "Selamat malam";
}
