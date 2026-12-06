"use client";

// Kotak statistik dashboard (gaya bento): jumlah dokumen, referensi, dan template tersedia.
import { BookMarked, FileText, LayoutGrid, type LucideIcon } from "lucide-react";
import Link from "next/link";
import type { DocumentSummary } from "@/lib/doc-types";
import type { Reference } from "@/lib/editor/citation-format";
import { useApi } from "@/lib/use-api";
import { CountUp } from "../count-up";

function Tile({ href, label, value, hint, icon: Icon, color }: { href: string; label: string; value: number | undefined; hint: string; icon: LucideIcon; color: string }) {
  return (
    <div className="pop-in">
      <Link href={href} className={`brutal-hover flex h-full flex-col justify-between gap-6 rounded-2xl border-2 border-ink ${color} p-5 text-ink shadow-pop`}>
        <span className="flex items-center justify-between text-sm font-bold">
          {label}
          <span className="sticker grid size-9 place-items-center rounded-xl bg-surface"><Icon aria-hidden className="size-4" /></span>
        </span>
        <span>
          <span className="block font-display text-5xl leading-none">{value === undefined ? "–" : <CountUp value={value} />}</span>
          <span className="mt-1.5 block text-xs font-medium text-ink/70">{hint}</span>
        </span>
      </Link>
    </div>
  );
}

export function DashboardStats() {
  const docs = useApi<DocumentSummary[]>("/documents");
  const refs = useApi<Reference[]>("/references");
  const catalog = useApi<unknown[]>("/catalog/templates");
  return (
    <>
      <Tile href="#docs-title" label="Dokumen" value={docs.data?.length} hint="sedang kamu tulis" icon={FileText} color="bg-pop-pink" />
      <Tile href="/references" label="Referensi" value={refs.data?.length} hint="di pustakamu" icon={BookMarked} color="bg-pop-cyan" />
      <Tile href="/templates" label="Template" value={catalog.data?.length} hint="tersedia di katalog" icon={LayoutGrid} color="bg-pop-lime" />
    </>
  );
}
