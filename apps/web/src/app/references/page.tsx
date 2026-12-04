import type { Metadata } from "next";
import { Suspense } from "react";
import { AppHeader, HeaderShell } from "@/components/app-header";
import { ReferenceLibrary } from "@/components/references/reference-library";

export const metadata: Metadata = { title: "Pustaka referensi" };

export default function Page() {
  return (
    <div className="flex flex-1 flex-col">
      <HeaderShell>
        <Suspense fallback={<span className="h-8 w-40" />}>
          <AppHeader />
        </Suspense>
      </HeaderShell>
      <main className="mx-auto w-full max-w-4xl flex-1 px-6 py-10">
        <ReferenceLibrary />
      </main>
    </div>
  );
}
