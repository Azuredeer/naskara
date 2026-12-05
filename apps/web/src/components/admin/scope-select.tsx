"use client";

import { useMemo } from "react";
import { scopeOptions, type InsightScope, type ScopeOption } from "@/lib/org";
import { useApi } from "@/lib/use-api";
import { inputBase } from "../ui";
import { useAdmin } from "./admin-context";

export { scopeKey, scopeQuery, type InsightScope, type ScopeOption } from "@/lib/org";

/** Cakupan yang dapat dilihat pengguna (kosong = tanpa akses Dasbor pilot/Umpan balik). */
export function useInsightScopes() {
  const { org } = useAdmin();
  const allowed = useApi<InsightScope[]>("/admin/insight-scopes");
  const options = useMemo(() => scopeOptions(allowed.data ?? [], org), [allowed.data, org]);
  return { loading: !allowed.data && !allowed.error, options };
}

export function ScopeSelect({ options, value, onChange }: { options: ScopeOption[]; value: string; onChange: (key: string) => void }) {
  if (options.length <= 1) return options[0] ? <p className="text-sm text-muted">Cakupan: <b>{options[0].label}</b></p> : null;
  return (
    <label className="flex items-center gap-2 text-sm">
      <span className="text-muted">Cakupan</span>
      <select aria-label="Cakupan data" className={`${inputBase} max-w-sm py-1`} value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => (
          <option key={o.key} value={o.key}>{"  ".repeat(o.depth)}{o.label}</option>
        ))}
      </select>
    </label>
  );
}
