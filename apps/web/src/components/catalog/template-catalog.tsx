"use client";

// Katalog template publik: folder per fakultas → klik → semua prodi fakultas itu beserta template Tugas Akhirnya
// (template prodi bila ada, selain itu template umum fakultas). Pencarian dari halaman depan langsung menampilkan prodi
// yang cocok di semua fakultas. Folder yang terbuka disimpan di URL (?fakultas=) agar tombol kembali browser berfungsi.
// "Pakai template ini" membuka dialog Dokumen baru dengan template terpilih (login dulu bila belum).
import { ArrowLeft, ArrowRight, Building2, CalendarDays, ChevronRight, Folder, GraduationCap, Layers, Search } from "lucide-react";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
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
type ProdiRow = { key: string; name: string; level: string; faculty: FacultyGroup; items: CatalogItem[] };

export function groupCatalog(items: CatalogItem[]): FacultyGroup[] {
  const map = new Map<string, FacultyGroup>();
  for (const it of items) {
    const university = it.university?.name ?? "Umum";
    const faculty = it.faculty?.name ?? (it.scope_type === "university" ? "Semua fakultas" : "Semua kampus");
    const key = it.faculty?.code ? `${it.university?.code ?? "umum"}-${it.faculty.code}`.toLowerCase() : `${university}|${faculty}`;
    if (!map.has(key)) map.set(key, { key, university, faculty, items: [] });
    map.get(key)!.items.push(it);
  }
  return [...map.values()].sort((a, b) => a.university.localeCompare(b.university, "id") || a.faculty.localeCompare(b.faculty, "id"));
}

const LEVEL_ORDER = ["D3", "D4", "S1", "Profesi", "S2", "S3"];
const levelRank = (l: string) => LEVEL_ORDER.indexOf(l) + 1 || LEVEL_ORDER.length + 1;

/** Prodi di satu fakultas beserta template yang berlaku: template prodi sendiri, selain itu template umum fakultas.
 *  `general` = template tanpa prodi (cakupan universitas/umum, atau template fakultas yang tidak dipakai prodi mana pun). */
export function prodiRows(g: FacultyGroup): { rows: ProdiRow[]; general: CatalogItem[] } {
  const level = new Map<string, string>();
  for (const it of g.items) for (const p of it.programs ?? []) level.set(p.name, p.level);
  const rows = new Map<string, ProdiRow>();
  const row = (name: string) => {
    if (!rows.has(name)) rows.set(name, { key: `${g.key}|${name}`, name, level: level.get(name) ?? "", faculty: g, items: [] });
    return rows.get(name)!;
  };
  const general: CatalogItem[] = [];
  for (const it of g.items) {
    if (it.study_program) row(it.study_program.name).items.push(it);
    else if (it.programs?.length) for (const p of it.programs) row(p.name).items.push(it);
    else general.push(it);
  }
  for (const r of rows.values()) {
    r.items.sort(
      (a, b) =>
        Number(!a.study_program) - Number(!b.study_program) ||
        a.document_type.name.localeCompare(b.document_type.name, "id") ||
        a.name.localeCompare(b.name, "id"),
    );
  }
  return {
    rows: [...rows.values()].sort((a, b) => levelRank(a.level) - levelRank(b.level) || a.name.localeCompare(b.name, "id")),
    general,
  };
}

const matches = (needle: string, ...xs: (string | undefined | null)[]) => xs.some((x) => x?.toLowerCase().includes(needle));

function withGeneral(g: FacultyGroup, rows: ProdiRow[], general: CatalogItem[]): ProdiRow[] {
  return general.length ? [...rows, { key: `${g.key}|*`, name: "Semua prodi", level: "", faculty: g, items: general }] : rows;
}

export function TemplateCatalog() {
  const data = useApi<CatalogItem[]>("/catalog/templates");
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const [q, setQ] = useState("");

  const groups = useMemo(() => groupCatalog(data.data ?? []), [data.data]);
  const open = groups.find((g) => g.key === params.get("fakultas")) ?? null;
  const total = data.data?.length ?? 0;
  const needle = q.trim().toLowerCase();

  function openFaculty(key: string | null) {
    setQ("");
    router.push(key ? `${pathname}?fakultas=${encodeURIComponent(key)}` : pathname, { scroll: false });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  // Pencarian: di halaman depan mencari prodi di semua fakultas; di dalam folder hanya prodi fakultas itu.
  const found = useMemo(() => {
    if (!needle) return [];
    return (open ? [open] : groups).flatMap((g) => {
      const { rows, general } = prodiRows(g);
      const hit = rows.filter((r) =>
        matches(needle, r.name, `${r.level} ${r.name}`, g.faculty, g.university, ...r.items.flatMap((it) => [it.name, it.document_type.name])),
      );
      return withGeneral(g, hit, general.filter((it) => matches(needle, it.name, it.document_type.name, g.faculty, g.university)));
    });
  }, [needle, open, groups]);

  return (
    <div className="space-y-8">
      {open ? (
        <m.div key="head-open" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={softSpring} className="max-w-3xl">
          <button
            type="button"
            onClick={() => openFaculty(null)}
            className="inline-flex items-center gap-1.5 text-sm font-medium text-muted transition-colors hover:text-foreground"
          >
            <ArrowLeft aria-hidden className="size-4" /> Semua fakultas
          </button>
          <h1 className="mt-4 font-display text-4xl leading-tight sm:text-5xl">{open.faculty}</h1>
          <p className="mt-3 flex items-center gap-1.5 text-muted">
            <Building2 aria-hidden className="size-4" /> {open.university}
          </p>
        </m.div>
      ) : (
        <m.div key="head-root" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={softSpring} className="max-w-2xl">
          <p className="inline-flex items-center gap-1.5 text-sm font-semibold text-muted">
            <Layers aria-hidden className="size-3.5" /> {total} template · {groups.length} fakultas
          </p>
          <h1 className="mt-3 font-display text-4xl leading-tight sm:text-5xl">Katalog template</h1>
          <p className="mt-3 text-muted">
            Pilih fakultas Anda, lalu temukan template Tugas Akhir prodi Anda. Setiap template disusun dari pedoman resmi prodi, fakultas, atau
            universitas — format mengikuti otomatis.
          </p>
        </m.div>
      )}

      <div className="relative max-w-2xl">
        <Search aria-hidden className="pointer-events-none absolute left-4 top-1/2 size-4 -translate-y-1/2 text-muted" />
        <input
          aria-label="Cari template"
          className={`${inputClass} h-12 rounded-full pl-11 text-[0.95rem]`}
          placeholder={open ? `Cari prodi di ${open.faculty}…` : "Cari prodi, fakultas, atau jenis dokumen…"}
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>

      <ErrorBox>{data.error ? "Katalog tidak dapat dimuat. Coba muat ulang halaman." : null}</ErrorBox>
      {data.loading && !data.data ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-hidden>
          {[0, 1, 2].map((i) => <div key={i} className="skeleton h-44 rounded-2xl" />)}
        </div>
      ) : !total ? (
        <Empty icon={Search}>Belum ada template yang terbit.</Empty>
      ) : needle ? (
        found.length ? (
          <ProdiGrid rows={found} showFaculty={!open} />
        ) : (
          <Empty icon={Search}>Tidak ada template yang cocok. Coba kata kunci lain.</Empty>
        )
      ) : open ? (
        <FacultyView group={open} />
      ) : (
        <FolderGrid groups={groups} onOpen={openFaculty} />
      )}
    </div>
  );
}

function FolderGrid({ groups, onOpen }: { groups: FacultyGroup[]; onOpen: (key: string) => void }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {groups.map((g, i) => {
        const { rows } = prodiRows(g);
        return (
          <m.li key={g.key} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ ...softSpring, delay: Math.min(i, 8) * 0.04 }}>
            <button
              type="button"
              onClick={() => onOpen(g.key)}
              aria-label={`Buka folder ${g.faculty}`}
              className="group flex h-full w-full flex-col rounded-2xl border border-border bg-surface p-5 text-left shadow-pop transition-[transform,border-color] duration-200 hover:-translate-y-1 hover:border-accent/40 focus-visible:outline-2 focus-visible:outline-accent"
            >
              <span className="flex items-start justify-between gap-3">
                <span className="grid size-11 place-items-center rounded-xl bg-accent/10 text-accent">
                  <Folder aria-hidden className="size-5" />
                </span>
                <ChevronRight aria-hidden className="mt-2 size-4 text-muted transition-transform group-hover:translate-x-0.5" />
              </span>
              <span className="mt-4 font-display text-[1.2rem] leading-snug">{g.faculty}</span>
              <span className="mt-1 text-sm text-muted">{g.university}</span>
              {!!rows.length && (
                <span className="mt-4 flex flex-wrap gap-1.5">
                  {rows.slice(0, 4).map((r) => (
                    <span key={r.key} className="rounded-full bg-subtle px-2 py-0.5 text-[11px] font-medium text-foreground/80">
                      {r.level && <span className="text-muted">{r.level} </span>}
                      {r.name}
                    </span>
                  ))}
                  {rows.length > 4 && <span className="px-1 py-0.5 text-[11px] text-muted">+{rows.length - 4} prodi</span>}
                </span>
              )}
              <span className="mt-auto pt-5 text-xs text-muted">
                {rows.length ? `${rows.length} prodi · ` : ""}
                {g.items.length} template
              </span>
            </button>
          </m.li>
        );
      })}
    </ul>
  );
}

function FacultyView({ group }: { group: FacultyGroup }) {
  const { rows, general } = useMemo(() => prodiRows(group), [group]);
  return (
    <div className="space-y-4">
      <p className="text-sm text-muted">{rows.length} prodi. Prodi yang belum punya template sendiri memakai template umum fakultas.</p>
      <ProdiGrid rows={withGeneral(group, rows, general)} showFaculty={false} />
    </div>
  );
}

function ProdiGrid({ rows, showFaculty }: { rows: ProdiRow[]; showFaculty: boolean }) {
  return (
    <ul className="grid gap-4 lg:grid-cols-2">
      <AnimatePresence mode="popLayout">
        {rows.map((r, i) => (
          <m.li
            key={r.key}
            layout
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ ...softSpring, delay: Math.min(i, 8) * 0.03 }}
            className="rounded-2xl border border-border bg-surface p-5 shadow-pop"
          >
            <div className="flex items-start gap-3">
              <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-subtle text-muted">
                <GraduationCap aria-hidden className="size-5" />
              </span>
              <div className="min-w-0">
                <h2 className="font-display text-[1.15rem] leading-snug">
                  {r.level && <span className="text-muted">{r.level} </span>}
                  {r.name}
                </h2>
                <p className="mt-0.5 text-xs text-muted">
                  {showFaculty ? `${r.faculty.faculty} · ${r.faculty.university}` : `${r.items.length} template`}
                </p>
              </div>
            </div>
            <ul className="mt-4 divide-y divide-border border-t border-border">
              {r.items.map((it) => (
                <TemplateRow key={it.version_id} it={it} />
              ))}
            </ul>
          </m.li>
        ))}
      </AnimatePresence>
    </ul>
  );
}

function TemplateRow({ it }: { it: CatalogItem }) {
  const own = !!it.study_program;
  return (
    <li className="flex flex-col gap-3 py-3.5 sm:flex-row sm:items-center">
      <div className="min-w-0 flex-1">
        <p className="flex flex-wrap items-center gap-1.5 text-[11px] font-semibold text-muted">
          <span className="rounded-full bg-subtle px-2 py-0.5">{it.document_type.name}</span>
          <span className={`rounded-full px-2 py-0.5 ${own ? "bg-accent/10 text-accent" : "bg-subtle"}`}>
            {own ? "Template prodi" : it.faculty ? "Template umum fakultas" : "Template umum"}
          </span>
        </p>
        <p className="mt-1.5 text-sm font-medium leading-snug">{it.name}</p>
        <p className="mt-1 flex items-center gap-2 text-xs text-muted">
          <span className="font-mono">v{it.version}</span>
          {it.published_at && (
            <span className="inline-flex items-center gap-1">
              <CalendarDays aria-hidden className="size-3.5" /> Terbit {formatDate(it.published_at)}
            </span>
          )}
        </p>
      </div>
      <Link
        href={`/dashboard?template=${it.version_id}`}
        aria-label={`Pakai template ${it.name}`}
        className="group inline-flex h-9 shrink-0 items-center justify-center gap-1.5 rounded-lg bg-accent px-3.5 text-sm font-medium text-white transition-colors hover:bg-accent-hover"
      >
        Pakai <ArrowRight aria-hidden className="size-4 transition-transform group-hover:translate-x-0.5" />
      </Link>
    </li>
  );
}
