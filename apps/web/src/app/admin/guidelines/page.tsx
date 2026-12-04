import type { Metadata } from "next";
import { GuidelineList } from "@/components/admin/guideline-list";

export const metadata: Metadata = { title: "Pedoman" };

export default function Page() {
  return <GuidelineList />;
}
