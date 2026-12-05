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
      className="rounded-md border border-border px-3 py-1.5 text-sm hover:bg-background disabled:opacity-60"
    >
      Keluar
    </button>
  );
}
