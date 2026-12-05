import type { Metadata } from "next";
import { ResetPasswordForm } from "@/components/account-forms";
import { AuthShell } from "@/components/auth-shell";

// Token ada di fragmen URL (#token=…), dibaca di klien; halaman tidak boleh di-cache atau dirujuk.
export const metadata: Metadata = { title: "Atur password baru", referrer: "no-referrer", robots: { index: false } };

export default function Page() {
  return (
    <AuthShell title="Atur password baru">
      <ResetPasswordForm />
    </AuthShell>
  );
}
