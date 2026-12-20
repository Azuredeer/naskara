"use client";

// Tema terang/gelap. Pilihan disimpan di localStorage ("naskara-theme": "light" | "dark"); tanpa pilihan,
// mengikuti pengaturan sistem. Kelas `dark` dipasang di <html> oleh THEME_SCRIPT sebelum halaman tampil,
// sehingga tidak ada kilatan putih saat memuat.
import { Moon, Sun } from "lucide-react";
import { useEffect, useSyncExternalStore } from "react";

const KEY = "naskara-theme";

export const THEME_SCRIPT = `(function(){try{var t=localStorage.getItem("${KEY}");var d=t?t==="dark":matchMedia("(prefers-color-scheme: dark)").matches;document.documentElement.classList.toggle("dark",d)}catch(e){}})();`;

const systemDark = () => window.matchMedia("(prefers-color-scheme: dark)").matches;

// Sumber kebenaran: kelas `dark` di <html> (bisa diubah tombol mana pun di halaman).
function subscribe(onChange: () => void) {
  const mo = new MutationObserver(onChange);
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  return () => mo.disconnect();
}
const isDark = () => document.documentElement.classList.contains("dark");

export function ThemeToggle({ className = "" }: { className?: string }) {
  const dark = useSyncExternalStore(subscribe, isDark, () => null);

  useEffect(() => {
    // Ikuti perubahan tema sistem selama pengguna belum memilih sendiri.
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => { if (!localStorage.getItem(KEY)) document.documentElement.classList.toggle("dark", mq.matches); };
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  const toggle = () => {
    const next = !isDark();
    document.documentElement.classList.toggle("dark", next);
    // Pilihan yang sama dengan sistem tidak perlu disimpan: tema tetap mengikuti sistem.
    if (next === systemDark()) localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, next ? "dark" : "light");
  };

  const label = dark ? "Pakai tema terang" : "Pakai tema gelap";
  return (
    <button type="button" onClick={toggle} aria-label={label} title={label}
      className={`grid size-9 shrink-0 place-items-center rounded-full text-muted transition-colors hover:bg-subtle hover:text-foreground ${className}`}>
      {dark ? <Sun aria-hidden className="size-[18px]" /> : <Moon aria-hidden className="size-[18px]" />}
    </button>
  );
}
