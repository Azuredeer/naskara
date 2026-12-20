"use client";

import { ArrowRight, Check } from "lucide-react";
import Link from "next/link";
import type { GuidelineSummary } from "@/lib/types";

type Step = { label: string; detail: string; done: boolean; href: string; action: string; why: string };

/** Lima langkah dari peraturan resmi sampai template dipakai mahasiswa, dihitung dari data pedoman. */
export function authoringSteps(g: GuidelineSummary): Step[] {
  const p = g.progress;
  const total = p?.required_total ?? 0;
  const filled = p?.required_filled ?? 0;
  const approved = p?.required_approved ?? 0;
  const templates = p?.templates ?? [];
  const draft = templates.find((t) => t.status === "draft" || t.status === "in_review") ?? templates[0];
  const published = templates.some((t) => t.status === "published");
  const base = `/admin/guidelines/${g.id}`;
  return [
    {
      label: "Unggah peraturan",
      detail: p?.source_count || g.file_id ? `${p?.source_count || 1} berkas` : "belum ada berkas",
      done: !!(p?.source_count || g.file_id),
      href: `${base}?tab=compose`,
      action: "Unggah PDF peraturan",
      why: "Unggah PDF panduan resmi (buku pedoman / SK). Semua nilai format nanti harus menunjuk halaman di berkas ini.",
    },
    {
      label: "Catat aturan format",
      detail: `${filled}/${total} aturan wajib`,
      done: total > 0 && filled >= total,
      href: `${base}?tab=compose`,
      action: "Lanjutkan mencatat aturan",
      why: "Isi margin, huruf, spasi, judul bab, dan lainnya. Pilih aturan di kiri, isi nilai, lalu tempel kalimat dari PDF sebagai bukti — sistem memeriksa kalimat itu otomatis.",
    },
    {
      label: "Buat template",
      detail: templates.length ? `${templates.length} template` : "belum ada",
      done: templates.length > 0,
      href: `/admin/templates?new=${g.id}`,
      action: "Buat template dari pedoman ini",
      why: "Pilih jenis dokumen dan susunan bab. Aturan yang sudah dicatat langsung terpasang; Anda tinggal merapikan urutan bab di tab Struktur.",
    },
    {
      label: "Verifikasi aturan",
      detail: `${approved}/${total} disetujui`,
      done: total > 0 && approved >= total,
      href: `${base}?tab=rules`,
      action: "Buka daftar verifikasi",
      why: "Approver mencocokkan setiap aturan dengan PDF lalu menekan Setujui. Template hanya bisa terbit bila semua aturan wajib sudah disetujui.",
    },
    {
      label: "Tinjau & terbitkan",
      detail: published ? "sudah terbit" : draft ? `v${draft.version} ${draft.status === "in_review" ? "dalam review" : "draf"}` : "—",
      done: published,
      href: draft ? `/admin/template-versions/${draft.version_id}` : `/admin/templates?new=${g.id}`,
      action: draft?.status === "in_review" ? "Buka review template" : "Ajukan review template",
      why: "Pratinjau PDF contoh, ajukan review, lalu approver lain menyetujui dan menerbitkan. Setelah terbit, template muncul di katalog mahasiswa.",
    },
  ];
}

/** Baris langkah ringkas + tombol "langkah berikutnya" dengan penjelasan bahasa sederhana. */
export function AuthoringSteps({ guideline, compact = false }: { guideline: GuidelineSummary; compact?: boolean }) {
  const steps = authoringSteps(guideline);
  const next = steps.findIndex((s) => !s.done);
  return (
    <div className="space-y-3">
      <ol aria-label="Langkah menyusun template" className="grid grid-cols-5 gap-1.5">
        {steps.map((s, i) => {
          const now = i === next;
          return (
            <li key={s.label} aria-current={now ? "step" : undefined} className="min-w-0">
              <span aria-hidden className={`block h-1 rounded-full ${s.done ? "bg-teal" : now ? "bg-accent" : "bg-subtle"}`} />
              <span className="mt-1.5 flex items-center gap-1 text-xs">
                {s.done ? <Check aria-hidden className="size-3 shrink-0 text-teal" /> : <span className="tabular-nums text-faint">{i + 1}</span>}
                <span className={`truncate ${now ? "font-medium text-foreground" : s.done ? "text-foreground/80" : "text-muted"}`}>{s.label}</span>
              </span>
              {!compact && <span className="block truncate text-[11px] text-muted">{s.detail}</span>}
              <span className="sr-only">{s.done ? "selesai" : now ? "langkah berikutnya" : "belum"}</span>
            </li>
          );
        })}
      </ol>
      {next >= 0 ? (
        <div className={`flex flex-wrap items-center justify-between gap-3 ${compact ? "" : "rounded-lg bg-background px-3.5 py-2.5"}`}>
          {!compact && <p className="min-w-0 max-w-2xl flex-1 text-sm text-muted"><b className="text-foreground">Langkah {next + 1}:</b> {steps[next].why}</p>}
          <Link
            href={steps[next].href}
            onClick={(e) => e.stopPropagation()}
            className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded-md border border-accent bg-accent px-2.5 text-xs font-medium text-white hover:bg-accent-hover"
          >
            {steps[next].action} <ArrowRight aria-hidden className="size-3.5" />
          </Link>
        </div>
      ) : (
        <p className="text-sm text-teal">Semua langkah selesai: template sudah terbit dan dapat dipilih mahasiswa.</p>
      )}
    </div>
  );
}
