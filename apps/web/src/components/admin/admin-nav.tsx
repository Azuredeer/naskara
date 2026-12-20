"use client";

import { BarChart3, BookOpenCheck, Building2, ImageIcon, LayoutTemplate, MessageSquareText, Settings, Users, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { isSuperAdmin } from "@/lib/access";
import { useAdmin } from "./admin-context";
import { useInsightScopes } from "./scope-select";

type Item = { href: string; label: string; icon: LucideIcon; also?: string };

export function AdminNav() {
  const path = usePathname();
  const { me } = useAdmin();
  const insight = useInsightScopes();
  const groups: { title: string; items: Item[] }[] = [
    {
      title: "Penyusunan",
      items: [
        { href: "/admin/guidelines", label: "Pedoman", icon: BookOpenCheck },
        { href: "/admin/templates", label: "Template", icon: LayoutTemplate, also: "/admin/template-versions" },
        { href: "/admin/assets", label: "Aset institusi", icon: ImageIcon },
      ],
    },
    ...(isSuperAdmin(me)
      ? [{ title: "Pengelolaan", items: [
          { href: "/admin/org", label: "Organisasi", icon: Building2 },
          { href: "/admin/users", label: "Pengguna & peran", icon: Users },
          { href: "/admin/settings", label: "Pengaturan", icon: Settings },
        ] }]
      : []),
    // Admin/approver berscope melihat data kampus/fakultasnya sendiri.
    ...(insight.options.length
      ? [{ title: "Pemantauan", items: [
          { href: "/admin/pilot", label: "Dasbor pilot", icon: BarChart3 },
          { href: "/admin/feedback", label: "Umpan balik", icon: MessageSquareText },
        ] }]
      : []),
  ];
  return (
    <nav aria-label="Menu admin" className="sticky top-20 w-52 shrink-0 self-start">
      {groups.map((g) => (
        <div key={g.title} className="mb-4">
          <p className="mb-1.5 px-3 text-xs text-faint">{g.title}</p>
          <ul className="space-y-0.5">
            {g.items.map(({ href, label, icon: Icon, also }) => {
              const active = path.startsWith(href) || (!!also && path.startsWith(also));
              return (
                <li key={href}>
                  <Link
                    href={href}
                    aria-current={active ? "page" : undefined}
                    className={`flex items-center gap-2.5 rounded-lg border px-3 py-2 text-sm transition-colors ${active ? "border-border bg-surface font-medium text-foreground shadow-card" : "border-transparent text-foreground/85 hover:-translate-y-px hover:border-border-strong hover:bg-surface hover:shadow-card"}`}
                  >
                    <Icon aria-hidden className={`size-4 ${active ? "" : "text-ink/70"}`} />
                    {label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}
