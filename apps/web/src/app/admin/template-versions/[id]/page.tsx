import type { Metadata } from "next";
import { Suspense } from "react";
import { TemplateVersionDetail } from "@/components/admin/template-version-detail";
import { Loading } from "@/components/ui";

export const metadata: Metadata = { title: "Versi template" };

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <TemplateVersionDetail />
    </Suspense>
  );
}
