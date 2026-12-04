import type { Registry, RegistrySpec, RuleStatus, RuleValue, VersionStatus } from "./types";

const num = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 3 });
const dateFmt = new Intl.DateTimeFormat("id-ID", { dateStyle: "medium" });
const dateTimeFmt = new Intl.DateTimeFormat("id-ID", { dateStyle: "medium", timeStyle: "short" });

export function formatDate(iso: string | null | undefined, withTime = false): string {
  if (!iso) return "—";
  return (withTime ? dateTimeFmt : dateFmt).format(new Date(iso));
}

export function formatValue(value: RuleValue, spec?: RegistrySpec): string {
  if (value === null || value === undefined) return "— (belum diketahui)";
  if (typeof value === "boolean") return value ? "Ya" : "Tidak";
  if (typeof value === "object") return `${num.format(value.amount)} ${value.unit}`;
  if (typeof value === "number") return spec?.type === "spasi" ? `${num.format(value)} spasi` : num.format(value);
  return value;
}

export function sameValue(a: RuleValue, b: RuleValue): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

export const RULE_STATUS: Record<RuleStatus, { label: string; tone: Tone }> = {
  unknown: { label: "Belum diketahui", tone: "gray" },
  extracted: { label: "Diekstrak", tone: "amber" },
  verified: { label: "Terverifikasi", tone: "blue" },
  approved: { label: "Disetujui", tone: "green" },
  deprecated: { label: "Usang", tone: "gray" },
  dummy: { label: "DUMMY", tone: "purple" },
};

export const VERSION_STATUS: Record<VersionStatus, { label: string; tone: Tone }> = {
  draft: { label: "Draft", tone: "gray" },
  in_review: { label: "Dalam review", tone: "amber" },
  published: { label: "Terbit", tone: "green" },
  archived: { label: "Diarsipkan", tone: "gray" },
};

export const ISSUE_STATUS = {
  open: { label: "Terbuka", tone: "red" },
  provisional: { label: "Keputusan sementara", tone: "amber" },
  resolved: { label: "Selesai", tone: "green" },
} as const satisfies Record<string, { label: string; tone: Tone }>;

export type Tone = "gray" | "amber" | "blue" | "green" | "purple" | "red";

// Nama kelompok rule_key (awalan sebelum titik pertama).
export const RULE_GROUPS: Record<string, string> = {
  document: "Dokumen",
  page: "Halaman",
  typography: "Tipografi",
  paragraph: "Paragraf",
  heading: "Judul",
  spacing: "Spasi & jarak",
  pagination: "Nomor halaman",
  caption: "Judul tabel & gambar",
  table: "Tabel",
  equation: "Persamaan",
  lists: "Daftar isi & daftar lain",
  numbering: "Penomoran",
  citation: "Sitasi",
  bibliography: "Daftar pustaka",
  abstract: "Abstrak",
  cover: "Halaman judul",
  approval: "Halaman pengesahan",
};

export function ruleGroup(key: string): string {
  const g = key.split(".")[0];
  return RULE_GROUPS[g] ?? g;
}

export function enumOptions(spec: RegistrySpec, registry: Registry): string[] {
  if (spec.values) return spec.values;
  const cat = spec.catalog ? registry.catalog[spec.catalog] : undefined;
  if (!cat) return [];
  return Array.isArray(cat) ? cat : Object.keys(cat);
}

export const SCOPE_LABEL = {
  global: "Global",
  university: "Universitas",
  faculty: "Fakultas",
  study_program: "Prodi",
} as const;
