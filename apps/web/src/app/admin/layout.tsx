import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";
import { AdminNav } from "@/components/admin/admin-nav";
import { AdminProvider } from "@/components/admin/admin-context";
import { AppHeader, HeaderShell } from "@/components/app-header";
import { isStaff } from "@/lib/access";
import { requireMe } from "@/lib/session";

export const metadata: Metadata = { title: { default: "Admin", template: "%s · Admin · USK Academic Writer" } };

async function StaffGate({ children }: { children: React.ReactNode }) {
  const me = await requireMe();
  if (!isStaff(me)) redirect("/dashboard");
  return <AdminProvider>{children}</AdminProvider>;
}

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex flex-1 flex-col">
      <HeaderShell>
        <Suspense fallback={<span className="h-8 w-40" />}>
          <AppHeader />
        </Suspense>
      </HeaderShell>
      <Suspense fallback={<p className="p-10 text-center text-sm text-muted">Memuat…</p>}>
        <StaffGate>
          <div className="mx-auto flex w-full max-w-[90rem] flex-1 gap-8 px-6 py-8">
            <AdminNav />
            <main className="min-w-0 flex-1">{children}</main>
          </div>
        </StaffGate>
      </Suspense>
    </div>
  );
}
