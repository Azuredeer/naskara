"use client";

// Kotak statistik dashboard (gaya bento): jumlah dokumen, referensi, dan template tersedia.
import { BookMarked, FileText, LayoutGrid, type LucideIcon } from "lucide-react";
import { motion } from "motion/react";
import Link from "next/link";
import type { DocumentSummary } from "@/lib/doc-types";
import type { Reference } from "@/lib/editor/citation-format";
import { useApi } from "@/lib/use-api";
import { CountUp } from "../count-up";
import { softSpring } from "../motion";

function Tile({ href, label, value, hint, icon: Icon, delay }: { href: string; label: string; value: number | undefined; hint: string; icon: LucideIcon; delay: number }) {
  return (
    <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ ...softSpring, delay }} whileHover={{ y: -3 }}>
      <Link href={href} className="flex h-full flex-col justify-between gap-6 rounded-2xl border border-border bg-surface p-5 shadow-card transition-shadow hover:shadow-pop">
        <span className="flex items-center justify-between text-sm font-medium text-muted">
          {label}
          <span className="grid size-8 place-items-center rounded-xl bg-accent-soft text-accent"><Icon aria-hidden className="size-4" /></span>
        </span>
        <span>
          <span className="block font-display text-4xl font-semibold leading-none">{value === undefined ? "–" : <CountUp value={value} />}</span>
          <span className="mt-1.5 block text-xs text-muted">{hint}</span>
        </span>
      </Link>
    </motion.div>
  );
}

export function DashboardStats() {
  const docs = useApi<DocumentSummary[]>("/documents");
  const refs = useApi<Reference[]>("/references");
  const catalog = useApi<unknown[]>("/catalog/templates");
  return (
    <>
      <Tile href="#docs-title" label="Dokumen" value={docs.data?.length} hint="sedang Anda tulis" icon={FileText} delay={0.05} />
      <Tile href="/references" label="Referensi" value={refs.data?.length} hint="di pustaka Anda" icon={BookMarked} delay={0.1} />
      <Tile href="/templates" label="Template" value={catalog.data?.length} hint="tersedia di katalog" icon={LayoutGrid} delay={0.15} />
    </>
  );
}
