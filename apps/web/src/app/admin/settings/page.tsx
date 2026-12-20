import type { Metadata } from "next";
import { GoogleSettingsPage } from "@/components/admin/google-settings";

export const metadata: Metadata = { title: "Pengaturan" };

export default function Page() {
  return <GoogleSettingsPage />;
}
