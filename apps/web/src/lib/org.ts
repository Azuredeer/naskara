// Data organisasi (kampus → fakultas → prodi): pencarian prodi & pilihan cakupan admin. Fungsi murni (diuji Vitest).
import type { OrgTree } from "./types";

export type ProgramOption = { id: string; name: string; faculty: string; university: string };

/** Semua prodi dengan nama fakultas & universitasnya, untuk pencarian. */
export function programOptions(org: OrgTree | undefined): ProgramOption[] {
  if (!org) return [];
  const fac = new Map(org.faculties.map((f) => [f.id, f]));
  const uni = new Map(org.universities.map((u) => [u.id, u.name]));
  return org.study_programs
    .map((p) => {
      const f = fac.get(p.faculty_id);
      return { id: p.id, name: p.name, faculty: f?.name ?? "", university: f ? (uni.get(f.university_id) ?? "") : "" };
    })
    .sort((a, b) => a.university.localeCompare(b.university) || a.faculty.localeCompare(b.faculty) || a.name.localeCompare(b.name));
}

/** Cocokkan semua kata kunci (tanpa membedakan huruf besar/kecil) dengan "prodi fakultas universitas". */
export function matchPrograms(options: ProgramOption[], query: string, limit = 8): ProgramOption[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return options.filter((o) => {
    const hay = `${o.name} ${o.faculty} ${o.university}`.toLowerCase();
    return words.every((w) => hay.includes(w));
  }).slice(0, limit);
}


export type InsightScope = { scope_type: "global" | "university" | "faculty" | "study_program"; scope_id: string | null; label: string };
export type ScopeOption = { key: string; scope_type: InsightScope["scope_type"]; scope_id: string | null; label: string; depth: number };

export const scopeKey = (s: { scope_type: string; scope_id: string | null }) => `${s.scope_type}:${s.scope_id ?? ""}`;
export const scopeQuery = (o: ScopeOption | undefined) =>
  o ? `scope_type=${o.scope_type}${o.scope_id ? `&scope_id=${o.scope_id}` : ""}` : "";

/** Cakupan yang boleh dilihat beserta turunannya (universitas → fakultas → prodi), berindentasi. */
export function scopeOptions(allowed: InsightScope[], org: OrgTree | undefined): ScopeOption[] {
  const out: ScopeOption[] = [];
  const seen = new Set<string>();
  const push = (o: Omit<ScopeOption, "key">) => {
    const key = scopeKey(o);
    if (!seen.has(key)) {
      seen.add(key);
      out.push({ ...o, key });
    }
  };
  const programs = (facultyId: string, depth: number) =>
    org?.study_programs.filter((p) => p.faculty_id === facultyId).forEach((p) =>
      push({ scope_type: "study_program", scope_id: p.id, label: p.name, depth }));
  const faculties = (uniId: string, depth: number) =>
    org?.faculties.filter((f) => f.university_id === uniId).forEach((f) => {
      push({ scope_type: "faculty", scope_id: f.id, label: f.name, depth });
      programs(f.id, depth + 1);
    });
  for (const s of allowed) {
    push({ scope_type: s.scope_type, scope_id: s.scope_id, label: s.label, depth: 0 });
    if (s.scope_type === "global") {
      org?.universities.forEach((u) => {
        push({ scope_type: "university", scope_id: u.id, label: u.name, depth: 1 });
        faculties(u.id, 2);
      });
    } else if (s.scope_type === "university" && s.scope_id) faculties(s.scope_id, 1);
    else if (s.scope_type === "faculty" && s.scope_id) programs(s.scope_id, 1);
  }
  return out;
}

