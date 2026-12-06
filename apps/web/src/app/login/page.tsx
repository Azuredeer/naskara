import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthForm } from "@/components/auth-form";
import { AuthShell } from "@/components/auth-shell";
import { AuthSkeleton } from "@/components/auth-skeleton";

export const metadata: Metadata = { title: "Masuk" };

export default function LoginPage() {
  return (
    <AuthShell title="Masuk">
      {/* useSearchParams membaca ?next= saat request */}
      <Suspense fallback={<AuthSkeleton fields={2} />}>
        <AuthForm mode="login" />
      </Suspense>
    </AuthShell>
  );
}
