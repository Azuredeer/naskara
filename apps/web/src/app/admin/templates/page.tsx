import type { Metadata } from "next";
import { TemplateList } from "@/components/admin/template-list";

export const metadata: Metadata = { title: "Template" };

export default function Page() {
  return <TemplateList />;
}
