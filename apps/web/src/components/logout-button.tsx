"use client";

import { useState } from "react";
import { api } from "@/lib/api";

export function LogoutButton() {
  const [pending, setPending] = useState(false);
  return (
    <button
      type="button"
      disabled={pending}
      onClick={async () => {
        setPending(true);
        try {
          await api("/auth/logout", { method: "POST" });
        } finally {
          // Navigasi penuh: membuang cache router berisi halaman milik sesi lama (lihat auth-form).
          window.location.replace("/login");
        }
      }}
      className="inline-flex h-9 items-center rounded-md border border-border bg-surface px-3.5 text-sm font-medium shadow-card hover:bg-subtle disabled:opacity-60"
    >
      Keluar
    </button>
  );
}
