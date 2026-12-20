import { cookies } from "next/headers";
import Link from "next/link";
import { Brand } from "./app-header";
import { ThemeToggle } from "./theme";

const link = "hidden rounded-md px-3 py-2 font-medium text-muted transition-colors hover:text-foreground sm:inline-block";
const cta = "rounded-lg bg-accent px-3.5 py-2 font-medium text-white transition-colors hover:bg-accent-hover sm:px-4";

/** Header halaman publik (beranda, katalog, panduan). Server Component: membaca cookie sesi secara optimistis. */
export async function PublicHeader() {
  const signedIn = (await cookies()).has("usk_session");
  return (
    <header className="sticky top-0 z-20 border-b border-border bg-background/90 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-3 px-4 sm:gap-6 sm:px-6">
        <Brand compact />
        <nav aria-label="Navigasi publik" className="flex flex-1 items-center justify-end gap-1 whitespace-nowrap text-sm">
          <Link href="/templates" className={link}>Katalog template</Link>
          <Link href="/panduan" className={link}>Panduan</Link>
          <Link href="/verifikasi" className={link.replace("sm:inline-block", "md:inline-block")}>Verifikasi PDF</Link>
          <ThemeToggle />
          {signedIn ? (
            <Link href="/dashboard" className={`${cta} ml-2`}>Ke dashboard</Link>
          ) : (
            <>
              <Link href="/login" className="rounded-md px-2.5 py-2 font-medium text-foreground transition-colors hover:text-accent sm:px-3">Masuk</Link>
              <Link href="/register" className={cta}>Daftar<span className="hidden sm:inline"> gratis</span></Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
