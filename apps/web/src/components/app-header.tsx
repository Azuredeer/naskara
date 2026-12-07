import { BookOpenText } from "lucide-react";
import Link from "next/link";
import { MainNav, UserMenu } from "@/components/app-nav";
import { FeedbackButton } from "@/components/feedback-button";
import { isStaff } from "@/lib/access";
import { requireMe } from "@/lib/session";

// Server Component: harus dirender di dalam <Suspense> (membaca sesi saat request).
export async function AppHeader() {
  const me = await requireMe();
  return (
    <div className="flex flex-1 items-center justify-between gap-4">
      <MainNav staff={isStaff(me)} />
      <div className="flex items-center gap-1">
        <FeedbackButton />
        <UserMenu name={me.user.display_name} email={me.user.email} />
      </div>
    </div>
  );
}

/** `compact`: di layar sangat sempit (< 400 px) hanya ikon; nama tetap terbaca lewat aria-label. */
export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link href="/dashboard" className="flex shrink-0 items-center gap-2" aria-label="USK Academic Writer — beranda">
      <span aria-hidden className="grid size-9 place-items-center rounded-lg border-2 border-ink bg-pop-yellow text-ink">
        <BookOpenText className="size-4.5" strokeWidth={2} />
      </span>
      <span className={`font-display text-[1.1rem] leading-none text-ink ${compact ? "hidden min-[400px]:inline" : ""}`}>
        USK <span className="text-accent">Academic Writer</span>
      </span>
    </Link>
  );
}

export function HeaderShell({ children }: { children: React.ReactNode }) {
  return (
    <header className="sticky top-0 z-20 border-b-2 border-ink bg-surface">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-6 px-6">
        <Brand />
        {children}
      </div>
    </header>
  );
}
