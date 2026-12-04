import type { Metadata } from "next";
import { Suspense } from "react";
import { GuidelineDetail } from "@/components/admin/guideline-detail";
import { Loading } from "@/components/ui";

export const metadata: Metadata = { title: "Detail pedoman" };

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <GuidelineDetail />
    </Suspense>
  );
}
