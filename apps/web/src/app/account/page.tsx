import type { Metadata } from "next";
import { Suspense } from "react";
import { AccountProfile } from "@/components/account-profile";
import { AppHeader, HeaderShell } from "@/components/app-header";
import { Loading } from "@/components/ui";

export const metadata: Metadata = { title: "Akun" };

export default function AccountPage() {
  return (
    <div className="flex flex-1 flex-col">
      <HeaderShell>
        <Suspense fallback={<span className="h-8 w-40" />}>
          <AppHeader />
        </Suspense>
      </HeaderShell>
      <main className="mx-auto w-full max-w-2xl flex-1 px-6 py-10">
        <h1 className="mb-6 font-display text-[1.75rem] font-semibold">Akun</h1>
        <Suspense fallback={<Loading />}>
          <AccountProfile />
        </Suspense>
      </main>
    </div>
  );
}
