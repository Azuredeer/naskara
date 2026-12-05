import type { Metadata } from "next";
import { ForgotPasswordForm } from "@/components/account-forms";
import { AuthShell } from "@/components/auth-shell";

export const metadata: Metadata = { title: "Lupa password" };

export default function Page() {
  return (
    <AuthShell title="Lupa password">
      <ForgotPasswordForm />
    </AuthShell>
  );
}
