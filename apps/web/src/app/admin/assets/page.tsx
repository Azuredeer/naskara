import type { Metadata } from "next";
import { InstitutionAssets } from "@/components/admin/institution-assets";

export const metadata: Metadata = { title: "Aset institusi" };

export default function Page() {
  return <InstitutionAssets />;
}
