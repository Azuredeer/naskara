"use client";

import { createContext, use, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, type Me } from "@/lib/api";
import type { OrgTree, Person, Registry } from "@/lib/types";
import { useApi } from "@/lib/use-api";

type AdminData = {
  me: Me | undefined;
  org: OrgTree | undefined;
  registry: Registry | undefined;
  reloadOrg: () => void;
};

const Ctx = createContext<AdminData | null>(null);

export function AdminProvider({ children }: { children: ReactNode }) {
  const me = useApi<Me>("/auth/me");
  const org = useApi<OrgTree>("/org");
  const registry = useApi<Registry>("/templates/rule-registry");
  const value = useMemo(
    () => ({ me: me.data, org: org.data, registry: registry.data, reloadOrg: org.reload }),
    [me.data, org.data, registry.data, org.reload],
  );
  return <Ctx value={value}>{children}</Ctx>;
}

export function useAdmin(): AdminData {
  const v = use(Ctx);
  if (!v) throw new Error("useAdmin harus dipakai di dalam AdminProvider");
  return v;
}

// Cache nama pengguna (verifikator, reviewer) agar tidak diminta berulang.
const peopleCache = new Map<string, Person>();

export function usePeople(ids: (string | null | undefined)[]): Map<string, Person> {
  const key = [...new Set(ids.filter((x): x is string => !!x))].sort().join(",");
  const [, force] = useState(0);
  useEffect(() => {
    const missing = key.split(",").filter((id) => id && !peopleCache.has(id));
    if (!missing.length) return;
    api<Person[]>(`/admin/people?ids=${missing.join(",")}`)
      .then((people) => {
        people.forEach((p) => peopleCache.set(p.id, p));
        force((n) => n + 1);
      })
      .catch(() => undefined);
  }, [key]);
  return peopleCache;
}

export function PersonName({ id, people }: { id: string | null; people: Map<string, Person> }) {
  if (!id) return <>—</>;
  return <>{people.get(id)?.display_name ?? "…"}</>;
}
