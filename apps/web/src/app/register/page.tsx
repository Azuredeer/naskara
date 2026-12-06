import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthForm } from "@/components/auth-form";
import { AuthShell } from "@/components/auth-shell";
import { AuthSkeleton } from "@/components/auth-skeleton";

export const metadata: Metadata = { title: "Daftar" };

export default function RegisterPage() {
  return (
    <AuthShell title="Buat akun mahasiswa">
      <Suspense fallback={<AuthSkeleton fields={5} />}>
        <AuthForm mode="register" />
      </Suspense>
    </AuthShell>
  );
}
