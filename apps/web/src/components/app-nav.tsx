"use client";

// Navigasi utama & menu pengguna (client: penanda halaman aktif, menu buka-tutup).
import { BookMarked, BookOpenText, ChevronDown, FileText, LayoutGrid, LogOut, Settings2, UserRound } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as m from "motion/react-m";
import { useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";

const LINKS = [
  { href: "/dashboard", label: "Dokumen", icon: FileText, match: (p: string) => p.startsWith("/dashboard") || p.startsWith("/documents") },
  { href: "/references", label: "Pustaka", icon: BookMarked, match: (p: string) => p.startsWith("/references") },
  { href: "/templates", label: "Katalog", icon: LayoutGrid, match: (p: string) => p.startsWith("/templates") },
];

export function MainNav({ staff }: { staff: boolean }) {
  const path = usePathname();
  const links = staff ? [...LINKS, { href: "/admin", label: "Admin", icon: Settings2, match: (p: string) => p.startsWith("/admin") }] : LINKS;
  return (
    <nav aria-label="Navigasi utama" className="flex items-center gap-1">
      {links.map(({ href, label, icon: Icon, match }) => {
        const active = match(path);
        return (
          <Link
            key={href}
            href={href}
            aria-current={active ? "page" : undefined}
            data-tour={`nav-${href.slice(1)}`}
            className={`relative inline-flex h-9 items-center gap-1.5 rounded-lg px-3 text-sm font-medium transition-colors ${active ? "text-foreground" : "text-muted hover:bg-subtle hover:text-foreground"}`}
          >
            {/* Penanda aktif meluncur ke menu yang dipilih (layoutId). */}
            {active && <m.span layoutId="nav-active" className="absolute inset-0 rounded-lg bg-subtle" transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }} />}
            <Icon aria-hidden className="relative size-4" />
            <span className="relative">{label}</span>
          </Link>
        );
      })}
    </nav>
  );
}

const initials = (name: string) =>
  name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]!.toUpperCase()).join("") || "?";

export function UserMenu({ name, email }: { name: string; email: string }) {
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => box.current && !box.current.contains(e.target as Node) && setOpen(false);
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  async function logout() {
    setPending(true);
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      // Navigasi penuh: membuang cache router berisi halaman milik sesi lama (lihat auth-form).
      window.location.replace("/login");
    }
  }

  return (
    <div ref={box} className="relative">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Menu akun ${name}`}
        onClick={() => setOpen((o) => !o)}
        className="inline-flex h-9 items-center gap-2 rounded-full pl-1 pr-2.5 text-sm transition-colors hover:bg-subtle"
      >
        <span aria-hidden className="grid size-8 place-items-center rounded-full bg-accent-soft text-[11px] font-medium text-accent">{initials(name)}</span>
        <span className="hidden max-w-36 truncate font-medium sm:inline">{name}</span>
        <ChevronDown aria-hidden className="size-4 text-muted" />
      </button>
      {open && (
        <div role="menu" className="animate-pop absolute right-0 z-30 mt-2 w-60 origin-top-right rounded-xl border border-border bg-surface p-1.5 shadow-pop">
          <div className="border-b border-border px-3 py-2">
            <p className="truncate text-sm font-medium">{name}</p>
            <p className="truncate text-xs text-muted">{email}</p>
          </div>
          <Link role="menuitem" href="/account" onClick={() => setOpen(false)} className="mt-1 flex items-center gap-2 rounded-md px-3 py-2 text-sm hover:bg-subtle">
            <UserRound aria-hidden className="size-4 text-muted" strokeWidth={1.5} /> Akun &amp; password
          </Link>
          <Link role="menuitem" href="/panduan" onClick={() => setOpen(false)} className="flex items-center gap-2 rounded-md px-3 py-2 text-sm hover:bg-subtle">
            <BookOpenText aria-hidden className="size-4 text-muted" strokeWidth={1.5} /> Panduan lengkap
          </Link>
          <button role="menuitem" type="button" disabled={pending} onClick={logout} className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-sm text-danger hover:bg-red-50 disabled:opacity-60">
            <LogOut aria-hidden className="size-4" /> Keluar
          </button>
        </div>
      )}
    </div>
  );
}
