import type { Metadata } from "next";
import { Suspense } from "react";
import { GuidelineList } from "@/components/admin/guideline-list";
import { Loading } from "@/components/ui";

export const metadata: Metadata = { title: "Pedoman" };

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <GuidelineList />
    </Suspense>
  );
}
