"use client";

// Kotak statistik dashboard (gaya bento): jumlah dokumen, referensi, dan template tersedia.
import Link from "next/link";
import type { DocumentSummary } from "@/lib/doc-types";
import type { Reference } from "@/lib/editor/citation-format";
import { useApi } from "@/lib/use-api";
import { CountUp } from "../count-up";

function Stat({ href, label, value }: { href: string; label: string; value: number | undefined }) {
  return (
    <Link href={href} className="rounded-lg px-3 py-1.5 text-right transition-colors hover:bg-subtle">
      <span className="block font-display text-2xl leading-none tabular-nums">{value === undefined ? "–" : <CountUp value={value} />}</span>
      <span className="mt-1 block text-xs text-muted">{label}</span>
    </Link>
  );
}

export function DashboardStats() {
  const docs = useApi<DocumentSummary[]>("/documents");
  const refs = useApi<Reference[]>("/references");
  const catalog = useApi<unknown[]>("/catalog/templates");
  return (
    <div className="flex gap-1">
      <Stat href="#docs-title" label="dokumen" value={docs.data?.length} />
      <Stat href="/references" label="referensi" value={refs.data?.length} />
      <Stat href="/templates" label="template tersedia" value={catalog.data?.length} />
    </div>
  );
}
