import type { StructureItem } from "./types";

/** Pilihan format dokumen dari template (template.schema.json `options`), dipilih mahasiswa di Data dokumen. */
export type FormatChoice = {
  value: string;
  label: string;
  help?: string | null;
  rules?: Record<string, { value: unknown; status: string }>;
  structure?: StructureItem[];
  omit?: string[];
  params?: Record<string, Record<string, unknown>>;
};
export type FormatOption = { key: string; label: string; help?: string | null; default: string; choices: FormatChoice[] };

type WithOptions = {
  rules: Record<string, { value: unknown; status: string }>;
  structure: StructureItem[];
  options?: FormatOption[];
};

export function chosenFormat(options: FormatOption[] | undefined, picked: Record<string, string> | undefined) {
  const out: Record<string, string> = {};
  for (const o of options ?? []) {
    const v = picked?.[o.key];
    out[o.key] = v && o.choices.some((c) => c.value === v) ? v : o.default;
  }
  return out;
}

/** Sama dengan uskcore.options.apply_options: pilihan diterapkan berurutan, yang belakangan menimpa. */
export function applyFormatOptions<T extends WithOptions>(template: T, picked: Record<string, string> | undefined): T {
  if (!template.options?.length) return template;
  const values = chosenFormat(template.options, picked);
  let rules = { ...template.rules };
  let structure = template.structure;
  for (const o of template.options) {
    const c = o.choices.find((x) => x.value === values[o.key]);
    if (!c) continue;
    if (c.rules) rules = { ...rules, ...c.rules };
    if (c.structure) structure = c.structure;
    if (c.omit?.length) structure = structure.filter((s) => !c.omit!.includes(s.key));
    if (c.params)
      structure = structure.map((s) =>
        c.params![s.key] ? { ...s, params: { ...((s.params as Record<string, unknown> | undefined) ?? {}), ...c.params![s.key] } } : s,
      );
  }
  return { ...template, rules, structure };
}
