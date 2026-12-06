"use client";

// Katalog template publik: dikelompokkan universitas → fakultas, bisa dicari & difilter. "Pakai template ini"
// membuka dialog Dokumen baru dengan template terpilih (login dulu bila belum).
import { ArrowRight, Building2, CalendarDays, GraduationCap, Layers, Search } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { formatDate } from "@/lib/format";
import { useApi } from "@/lib/use-api";
import { softSpring } from "../motion";
import { Empty, ErrorBox, inputClass } from "../ui";

type Org = { id: string; code: string; name: string } | null;
export type CatalogItem = {
  version_id: string;
  name: string;
  version: string;
  document_type: { code: string; name: string };
  variant: string | null;
  published_at: string | null;
  scope_type: "global" | "university" | "faculty" | "study_program";
  university: Org;
  faculty: Org;
  study_program: Org;
  programs?: { name: string; level: string }[];
};

type FacultyGroup = { key: string; university: string; faculty: string; items: CatalogItem[] };

export function groupCatalog(items: CatalogItem[]): FacultyGroup[] {
  const map = new Map<string, FacultyGroup>();
  for (const it of items) {
    const university = it.university?.name ?? "Umum";
    const faculty = it.faculty?.name ?? (it.scope_type === "university" ? "Semua fakultas" : "Semua kampus");
    const key = `${university}|${faculty}`;
    if (!map.has(key)) map.set(key, { key, university, faculty, items: [] });
    map.get(key)!.items.push(it);
  }
  return [...map.values()].sort((a, b) => a.university.localeCompare(b.university, "id") || a.faculty.localeCompare(b.faculty, "id"));
}

const scopeLabel = (it: CatalogItem) =>
  it.study_program ? `Prodi ${it.study_program.name}` : it.faculty ? `Dipakai ${it.programs?.length ? `${it.programs.length} prodi` : "semua prodi"} di fakultas ini` : it.university ? "Semua fakultas" : "Umum";

export function TemplateCatalog() {
  const data = useApi<CatalogItem[]>("/catalog/templates");
  const [q, setQ] = useState("");
  const [faculty, setFaculty] = useState<string>("all");

  const groups = useMemo(() => groupCatalog(data.data ?? []), [data.data]);
  const shown = useMemo(() => {
    const n = q.trim().toLowerCase();
    return groups
      .filter((g) => faculty === "all" || g.key === faculty)
      .map((g) => ({
        ...g,
        items: g.items.filter((it) => !n || [it.name, it.document_type.name, it.study_program?.name, g.faculty, g.university, ...(it.programs ?? []).map((p) => `${p.level} ${p.name}`)].some((x) => x?.toLowerCase().includes(n))),
      }))
      .filter((g) => g.items.length);
  }, [groups, q, faculty]);
  const total = data.data?.length ?? 0;

  return (
    <div className="space-y-8">
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={softSpring} className="max-w-2xl">
        <p className="inline-flex items-center gap-1.5 rounded-full bg-accent-soft px-3 py-1 text-xs font-semibold text-accent">
          <Layers aria-hidden className="size-3.5" /> {total} template tersedia
        </p>
        <h1 className="mt-3 font-display text-4xl font-semibold leading-tight sm:text-5xl">Katalog template</h1>
        <p className="mt-3 text-muted">
          Setiap template disusun dari pedoman resmi prodi, fakultas, atau universitas. Pilih milik prodi Anda, lalu mulai menulis — format mengikuti otomatis.
        </p>
      </motion.div>

      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search aria-hidden className="pointer-events-none absolute left-4 top-1/2 size-4 -translate-y-1/2 text-muted" />
          <input aria-label="Cari template" className={`${inputClass} h-12 rounded-full pl-11 text-[0.95rem]`} placeholder="Cari prodi, fakultas, atau jenis dokumen…" value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <select aria-label="Filter fakultas" className={`${inputClass} h-12 rounded-full px-4 sm:w-72`} value={faculty} onChange={(e) => setFaculty(e.target.value)}>
          <option value="all">Semua fakultas</option>
          {groups.map((g) => <option key={g.key} value={g.key}>{g.faculty} — {g.university}</option>)}
        </select>
      </div>

      <ErrorBox>{data.error ? "Katalog tidak dapat dimuat. Coba muat ulang halaman." : null}</ErrorBox>
      {data.loading && !data.data ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-hidden>
          {[0, 1, 2].map((i) => <div key={i} className="skeleton h-48 rounded-2xl" />)}
        </div>
      ) : !shown.length ? (
        <Empty icon={Search}>{total ? "Tidak ada template yang cocok. Coba kata kunci lain." : "Belum ada template yang terbit."}</Empty>
      ) : (
        <div className="space-y-10">
          <AnimatePresence mode="popLayout">
            {shown.map((g) => (
              <motion.section key={g.key} layout aria-label={`${g.faculty}, ${g.university}`} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                <div className="mb-4 flex items-center gap-3">
                  <span className="grid size-10 place-items-center rounded-xl bg-accent text-white"><Building2 aria-hidden className="size-5" /></span>
                  <div>
                    <h2 className="text-lg font-semibold leading-tight">{g.faculty}</h2>
                    <p className="text-sm text-muted">{g.university} · {g.items.length} template</p>
                  </div>
                </div>
                <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {g.items.map((it, i) => (
                    <motion.li
                      key={it.version_id}
                      layout
                      initial={{ opacity: 0, y: 16 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ ...softSpring, delay: Math.min(i, 8) * 0.04 }}
                      whileHover={{ y: -4 }}
                      className="group flex flex-col rounded-2xl border border-border bg-surface p-5 shadow-card transition-shadow hover:shadow-pop"
                    >
                      <span className="inline-flex w-fit items-center gap-1 rounded-full bg-subtle px-2.5 py-0.5 text-[11px] font-semibold text-muted">
                        <GraduationCap aria-hidden className="size-3.5" /> {it.document_type.name}
                      </span>
                      <h3 className="mt-3 font-display text-[1.1rem] font-semibold leading-snug">{it.name}</h3>
                      <p className="mt-1 text-sm text-muted">{scopeLabel(it)}</p>
                      {!!it.programs?.length && (
                        <ul aria-label={`Prodi yang memakai ${it.name}`} className="mt-3 flex flex-wrap gap-1.5">
                          {it.programs.map((p) => (
                            <li key={`${p.level}-${p.name}`} className="rounded-full bg-subtle px-2 py-0.5 text-[11px] font-medium text-foreground/80">
                              <span className="text-muted">{p.level}</span> {p.name}
                            </li>
                          ))}
                        </ul>
                      )}
                      <p className="mt-4 flex items-center gap-3 text-xs text-muted">
                        <span className="rounded-md bg-subtle px-1.5 py-0.5 font-mono">v{it.version}</span>
                        {it.published_at && <span className="inline-flex items-center gap-1"><CalendarDays aria-hidden className="size-3.5" /> Terbit {formatDate(it.published_at)}</span>}
                      </p>
                      <Link
                        href={`/dashboard?template=${it.version_id}`}
                        aria-label={`Pakai template ${it.name}`}
                        className="mt-5 inline-flex h-10 items-center justify-center gap-1.5 rounded-full bg-accent px-4 text-sm font-medium text-white transition-transform hover:bg-accent-hover active:scale-[0.97]"
                      >
                        Pakai template ini <ArrowRight aria-hidden className="size-4 transition-transform group-hover:translate-x-0.5" />
                      </Link>
                    </motion.li>
                  ))}
                </ul>
              </motion.section>
            ))}
          </AnimatePresence>
        </div>
      )}
    </div>
  );
}
