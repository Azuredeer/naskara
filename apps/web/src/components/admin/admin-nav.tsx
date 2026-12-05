"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { isSuperAdmin } from "@/lib/access";
import { useAdmin } from "./admin-context";
import { useInsightScopes } from "./scope-select";

export function AdminNav() {
  const path = usePathname();
  const { me } = useAdmin();
  const insight = useInsightScopes();
  const items = [
    { href: "/admin/guidelines", label: "Pedoman" },
    { href: "/admin/templates", label: "Template", also: "/admin/template-versions" },
    { href: "/admin/assets", label: "Aset institusi" },
    ...(isSuperAdmin(me)
      ? [
          { href: "/admin/org", label: "Organisasi" },
          { href: "/admin/users", label: "Pengguna & peran" },
        ]
      : []),
    // Admin/approver berscope melihat data kampus/fakultasnya sendiri.
    ...(insight.options.length
      ? [
          { href: "/admin/pilot", label: "Dasbor pilot" },
          { href: "/admin/feedback", label: "Umpan balik" },
        ]
      : []),
  ];
  return (
    <nav className="w-48 shrink-0">
      <p className="mb-2 px-3 text-xs font-medium uppercase tracking-wide text-muted">Administrasi</p>
      <ul className="space-y-0.5">
        {items.map((i) => {
          const active = path.startsWith(i.href) || (i.also && path.startsWith(i.also));
          return (
            <li key={i.href}>
              <Link
                href={i.href}
                className={`block rounded-md px-3 py-1.5 text-sm ${active ? "bg-accent/10 font-medium text-accent" : "text-foreground hover:bg-surface"}`}
              >
                {i.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
