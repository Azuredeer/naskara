import Link from "next/link";
import { FeedbackButton } from "@/components/feedback-button";
import { LogoutButton } from "@/components/logout-button";
import { isStaff } from "@/lib/access";
import { requireMe } from "@/lib/session";

// Server Component: harus dirender di dalam <Suspense> (membaca sesi saat request).
export async function AppHeader() {
  const me = await requireMe();
  return (
    <div className="flex items-center gap-5 text-sm">
      <nav className="flex gap-4">
        <Link href="/dashboard" className="text-muted hover:text-foreground">Dashboard</Link>
        {isStaff(me) && <Link href="/admin" className="text-muted hover:text-foreground">Admin</Link>}
      </nav>
      <FeedbackButton />
      <Link href="/change-password" className="text-muted hover:text-foreground" title="Ganti password">{me.user.display_name}</Link>
      <LogoutButton />
    </div>
  );
}

export function HeaderShell({ children }: { children: React.ReactNode }) {
  return (
    <header className="border-b border-border bg-surface">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3">
        <Link href="/dashboard" className="font-semibold text-accent">USK Academic Writer</Link>
        {children}
      </div>
    </header>
  );
}
