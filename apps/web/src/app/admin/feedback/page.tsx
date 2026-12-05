import type { Metadata } from "next";
import { FeedbackAdmin } from "@/components/admin/feedback-admin";

export const metadata: Metadata = { title: "Umpan balik" };

export default function Page() {
  return <FeedbackAdmin />;
}
