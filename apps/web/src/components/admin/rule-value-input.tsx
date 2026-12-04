"use client";

import { enumOptions } from "@/lib/format";
import type { Length, Registry, RegistrySpec, RuleValue } from "@/lib/types";
import { inputBase, inputClass } from "../ui";

/** Input nilai aturan sesuai tipe di rule registry. Nilai kosong = null (belum diketahui). */
export function RuleValueInput({
  spec,
  registry,
  value,
  onChange,
}: {
  spec: RegistrySpec;
  registry: Registry;
  value: RuleValue;
  onChange: (v: RuleValue) => void;
}) {
  const hint = [
    spec.min !== undefined && `min ${spec.min}`,
    spec.max !== undefined && `maks ${spec.max}`,
    spec.range_unit && `(${spec.range_unit})`,
  ]
    .filter(Boolean)
    .join(" ");

  if (spec.type === "boolean") {
    return (
      <select className={inputClass} value={value === null ? "" : String(value)} onChange={(e) => onChange(e.target.value === "" ? null : e.target.value === "true")}>
        <option value="">— belum diketahui —</option>
        <option value="true">Ya</option>
        <option value="false">Tidak</option>
      </select>
    );
  }
  if (spec.type === "enum") {
    return (
      <select className={inputClass} value={(value as string) ?? ""} onChange={(e) => onChange(e.target.value || null)}>
        <option value="">— belum diketahui —</option>
        {enumOptions(spec, registry).map((o) => (
          <option key={o} value={o}>{o}</option>
        ))}
      </select>
    );
  }
  if (spec.type === "length") {
    const len = (value as Length | null) ?? null;
    return (
      <div className="flex gap-2">
        <input
          type="number"
          step="any"
          className={inputClass}
          placeholder="kosong = belum diketahui"
          value={len?.amount ?? ""}
          onChange={(e) =>
            onChange(e.target.value === "" ? null : { amount: Number(e.target.value), unit: (len?.unit ?? spec.units?.[0] ?? "cm") as Length["unit"] })
          }
        />
        <select
          className={`${inputBase} w-24`}
          value={len?.unit ?? spec.units?.[0]}
          disabled={!len}
          onChange={(e) => len && onChange({ ...len, unit: e.target.value as Length["unit"] })}
        >
          {spec.units?.map((u) => <option key={u}>{u}</option>)}
        </select>
        {hint && <span className="self-center whitespace-nowrap text-xs text-muted">{hint}</span>}
      </div>
    );
  }
  if (spec.type === "string") {
    return (
      <input
        className={inputClass}
        maxLength={spec.max_length}
        value={(value as string) ?? ""}
        placeholder="kosong = belum diketahui"
        onChange={(e) => onChange(e.target.value === "" ? null : e.target.value)}
      />
    );
  }
  // number | integer | spasi
  return (
    <div className="flex items-center gap-2">
      <input
        type="number"
        step={spec.type === "integer" ? 1 : "any"}
        className={inputClass}
        placeholder="kosong = belum diketahui"
        value={(value as number | null) ?? ""}
        onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}
      />
      <span className="whitespace-nowrap text-xs text-muted">
        {spec.type === "spasi" ? "spasi " : ""}
        {hint}
      </span>
    </div>
  );
}
