import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Suspense } from "react";
import { ChangePasswordForm } from "@/components/account-forms";
import { AuthShell } from "@/components/auth-shell";
import { LogoutButton } from "@/components/logout-button";
import { getMe } from "@/lib/session";

export const metadata: Metadata = { title: "Ganti password" };

async function Content() {
  const me = await getMe();
  if (!me) redirect("/login?next=/change-password");
  const forced = me.user.must_change_password;
  return (
    <>
      <ChangePasswordForm forced={forced} />
      <div className="mt-4 flex items-center justify-between text-sm">
        {forced ? <span className="text-muted">{me.user.email}</span> : <Link href="/dashboard" className="text-accent underline">Kembali</Link>}
        <LogoutButton />
      </div>
    </>
  );
}

export default function Page() {
  return (
    <AuthShell title="Ganti password">
      <Suspense fallback={<p className="text-sm text-muted">Memuat…</p>}>
        <Content />
      </Suspense>
    </AuthShell>
  );
}
