import type { Metadata } from "next";
import { OrgAdmin } from "@/components/admin/org-admin";

export const metadata: Metadata = { title: "Organisasi" };

export default function Page() {
  return <OrgAdmin />;
}
