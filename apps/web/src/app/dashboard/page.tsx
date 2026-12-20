import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { AppHeader, HeaderShell } from "@/components/app-header";
import { DashboardStats } from "@/components/documents/dashboard-stats";
import { DocumentList } from "@/components/documents/document-list";
import { DashboardTour } from "@/components/tour/tours";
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
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm text-muted">{greeting()}, {firstName}</p>
          <h1 className="font-display text-[2rem] leading-tight">Dokumen kamu</h1>
          <p className="mt-1 text-xs text-muted">
            {user.email}
            {user.student_id && <> · NPM {user.student_id}</>}
            {roles.filter((r) => r.role !== "student").map((r) => ` · ${ROLE_LABELS[r.role]}`).join("")}
          </p>
        </div>
        <DashboardStats />
      </div>

      {!user.study_program_id && roles.some((r) => r.role === "student") && (
        <p role="note" className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-sm text-foreground">
          Program studi Anda belum diisi. <Link href="/account" className="font-medium underline">Lengkapi di halaman Akun</Link> agar
          admin kampus Anda dapat membantu.
        </p>
      )}

      <div data-tour="doc-list">
        <DocumentList />
      </div>
      <DashboardTour />
    </div>
  );
}

// Zona waktu WIB (pengguna utama di Aceh); hanya untuk sapaan.
function greeting(): string {
  const h = Number(new Intl.DateTimeFormat("id-ID", { hour: "numeric", hour12: false, timeZone: "Asia/Jakarta" }).format(new Date()));
  return h < 11 ? "Selamat pagi" : h < 15 ? "Selamat siang" : h < 18 ? "Selamat sore" : "Selamat malam";
}
