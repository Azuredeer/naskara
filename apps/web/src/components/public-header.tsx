import { cookies } from "next/headers";
import Link from "next/link";
import { Brand } from "./app-header";

/** Header halaman publik (beranda, katalog). Server Component: membaca cookie sesi secara optimistis. */
export async function PublicHeader() {
  const signedIn = (await cookies()).has("usk_session");
  return (
    <header className="sticky top-0 z-20 border-b border-border/70 bg-background/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-6">
        <Brand />
        <nav aria-label="Navigasi publik" className="flex flex-1 items-center justify-end gap-1 text-sm">
          <Link href="/templates" className="rounded-full px-3.5 py-2 font-medium text-muted hover:bg-subtle hover:text-foreground">Katalog template</Link>
          {signedIn ? (
            <Link href="/dashboard" className="rounded-full bg-accent px-4 py-2 font-medium text-white shadow-card hover:bg-accent-hover">Ke dashboard</Link>
          ) : (
            <>
              <Link href="/login" className="rounded-full px-3.5 py-2 font-medium text-foreground hover:bg-subtle">Masuk</Link>
              <Link href="/register" className="rounded-full bg-accent px-4 py-2 font-medium text-white shadow-card hover:bg-accent-hover">Daftar gratis</Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
