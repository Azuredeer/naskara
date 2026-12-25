// Pemeriksaan wewenang di sisi UI (hanya untuk menampilkan/menyembunyikan tombol).
// Keputusan sebenarnya tetap di API; aturan hierarki sama dengan app/modules/access/service.py.
import type { Me, Role } from "./api";
import type { OrgTree, ScopeType } from "./types";

type Scope = { type: ScopeType; id: string | null };

function ancestors(scope: Scope, org: OrgTree | undefined): Scope[] {
  const chain: Scope[] = [scope, { type: "global", id: null }];
  let facId: string | null = null;
  if (scope.type === "study_program") {
    facId = org?.study_programs.find((s) => s.id === scope.id)?.faculty_id ?? null;
    if (facId) chain.push({ type: "faculty", id: facId });
  } else if (scope.type === "faculty") {
    facId = scope.id;
  }
  const uniId = facId ? org?.faculties.find((f) => f.id === facId)?.university_id : null;
  if (uniId) chain.push({ type: "university", id: uniId });
  return chain;
}

/** Template umum (cakupan fakultas/universitas) boleh menjadi induk template di bawah cakupannya
 *  (sama dengan is_general_for di app/modules/templates/service.py). */
export function isGeneralFor(parent: Scope, child: Scope, org?: OrgTree): boolean {
  return (parent.type === "faculty" || parent.type === "university")
    && ancestors(child, org).some((s) => s.type === parent.type && s.id === parent.id);
}

export function hasRole(me: Me | undefined, roles: Role["role"][], scope: Scope, org?: OrgTree): boolean {
  if (!me) return false;
  if (me.roles.some((r) => r.role === "super_admin" && r.scope_type === "global")) return true;
  const allowed = ancestors(scope, org);
  return me.roles.some(
    (r) => roles.includes(r.role) && allowed.some((s) => s.type === r.scope_type && s.id === r.scope_id),
  );
}

export const STAFF_ROLES: Role["role"][] = ["template_admin", "template_approver", "super_admin"];

export function isStaff(me: Me | undefined): boolean {
  return !!me?.roles.some((r) => STAFF_ROLES.includes(r.role));
}

export function isSuperAdmin(me: Me | undefined): boolean {
  return !!me?.roles.some((r) => r.role === "super_admin" && r.scope_type === "global");
}

export function scopeName(type: ScopeType, id: string | null, org?: OrgTree): string {
  if (type === "global") return "Global";
  const list =
    type === "university" ? org?.universities : type === "faculty" ? org?.faculties : org?.study_programs;
  return list?.find((x) => x.id === id)?.name ?? "…";
}
