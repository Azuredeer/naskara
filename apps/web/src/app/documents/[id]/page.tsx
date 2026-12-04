import type { Metadata } from "next";
import { Suspense } from "react";
import { AppHeader, HeaderShell } from "@/components/app-header";
import { DocumentEditor } from "@/components/editor/document-editor";
import { Loading } from "@/components/ui";

export const metadata: Metadata = { title: "Editor" };

export default function Page() {
  return (
    <div className="flex h-screen flex-col">
      <HeaderShell>
        <Suspense fallback={<span className="h-8 w-40" />}>
          <AppHeader />
        </Suspense>
      </HeaderShell>
      <Suspense fallback={<Loading />}>
        <DocumentEditor />
      </Suspense>
    </div>
  );
}
