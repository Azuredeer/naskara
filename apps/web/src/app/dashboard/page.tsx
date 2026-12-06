import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { AppHeader, HeaderShell } from "@/components/app-header";
import { DashboardStats } from "@/components/documents/dashboard-stats";
import { PopIn, SpinStar } from "@/components/gsap-fx";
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
      <PopIn className="grid gap-5 md:grid-cols-2 lg:grid-cols-5">
        {/* Kartu sapaan besar (bento, gaya komik) */}
        <section className="pop-in halftone relative overflow-hidden rounded-2xl border-2 border-ink bg-pop-yellow p-6 text-ink shadow-pop md:col-span-2">
          <p className="text-sm font-semibold">{greeting()}</p>
          <h1 className="mt-1 font-display text-[2.2rem] leading-tight">Halo, {firstName}!</h1>
          <p className="mt-2 max-w-sm text-sm text-ink/80">Lanjutkan tulisanmu. Format halaman, penomoran, dan daftar pustaka kami urus.</p>
          <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
            <span className="font-medium">{user.email}</span>
            {user.student_id && <><span aria-hidden>·</span><span>NPM {user.student_id}</span></>}
            {roles.map((r) => (
              <span key={r.id} className="rounded-full border-2 border-ink bg-surface px-2.5 py-0.5 font-bold">
                {ROLE_LABELS[r.role]}
                {r.scope_type !== "global" && ` · ${r.scope_type}`}
              </span>
            ))}
          </div>
          <SpinStar className="absolute -right-3 -top-3 size-16" />
        </section>
        <DashboardStats />
      </PopIn>

      {!user.study_program_id && roles.some((r) => r.role === "student") && (
        <p role="note" className="rounded-xl border-2 border-ink bg-pop-yellow/40 px-4 py-2.5 text-sm text-ink shadow-card">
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
