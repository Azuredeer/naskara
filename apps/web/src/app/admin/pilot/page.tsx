import type { Metadata } from "next";
import { PilotDashboard } from "@/components/admin/pilot-dashboard";

export const metadata: Metadata = { title: "Dasbor pilot" };

export default function Page() {
  return <PilotDashboard />;
}
