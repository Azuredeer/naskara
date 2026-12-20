import Link from "next/link";
import { MainNav, UserMenu } from "@/components/app-nav";
import { FeedbackButton } from "@/components/feedback-button";
import { ThemeToggle } from "@/components/theme";
import { TourButton } from "@/components/tour/tours";
import { isStaff } from "@/lib/access";
import { requireMe } from "@/lib/session";

// Server Component: harus dirender di dalam <Suspense> (membaca sesi saat request).
export async function AppHeader() {
  const me = await requireMe();
  return (
    <div className="flex flex-1 items-center justify-between gap-4">
      <MainNav staff={isStaff(me)} />
      <div className="flex items-center gap-1">
        <TourButton />
        <FeedbackButton />
        <ThemeToggle />
        <UserMenu name={me.user.display_name} email={me.user.email} />
      </div>
    </div>
  );
}

/** `compact`: di layar sangat sempit (< 400 px) hanya ikon; nama tetap terbaca lewat aria-label. */
export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link href="/dashboard" className="flex shrink-0 items-center gap-2" aria-label="Naskara — beranda">
      <BrandMark />
      <span className={`text-[15px] font-semibold leading-none tracking-[-0.01em] text-foreground ${compact ? "hidden min-[400px]:inline" : ""}`}>
        Naskara
      </span>
    </Link>
  );
}

/** Tanda: selembar halaman dengan garis margin kiri, satu warna (biru tinta). */
export function BrandMark({ className = "size-7" }: { className?: string }) {
  return (
    <svg aria-hidden viewBox="0 0 28 28" className={`shrink-0 ${className}`}>
      <rect x="5.5" y="2.5" width="17" height="23" rx="2" className="fill-accent" />
      <line x1="10" y1="5" x2="10" y2="23" stroke="white" strokeOpacity="0.55" strokeWidth="1" strokeDasharray="1.5 1.5" />
      <rect x="12.5" y="8" width="7" height="1.6" rx="0.8" fill="white" />
      <rect x="12.5" y="12" width="7" height="1.6" rx="0.8" fill="white" fillOpacity="0.7" />
      <rect x="12.5" y="16" width="5" height="1.6" rx="0.8" fill="white" fillOpacity="0.7" />
    </svg>
  );
}

export function HeaderShell({ children }: { children: React.ReactNode }) {
  return (
    <header className="sticky top-0 z-20 border-b border-border bg-surface/95 backdrop-blur-sm">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-6 px-6">
        <Brand />
        {children}
      </div>
    </header>
  );
}
