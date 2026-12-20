import type { Metadata } from "next";
import { Suspense } from "react";
import { TemplateList } from "@/components/admin/template-list";
import { Loading } from "@/components/ui";

export const metadata: Metadata = { title: "Template" };

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <TemplateList />
    </Suspense>
  );
}
