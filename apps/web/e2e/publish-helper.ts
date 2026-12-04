import { expect, request, type APIRequestContext } from "@playwright/test";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";
const BASE = "http://localhost:3000";

export async function apiAs(email: string): Promise<APIRequestContext> {
  const ctx = await request.newContext({ baseURL: BASE, extraHTTPHeaders: { Origin: BASE } });
  const r = await ctx.post("/api/v1/auth/login", { data: { email, password: PASSWORD } });
  expect(r.ok()).toBeTruthy();
  const csrf = (await ctx.storageState()).cookies.find((c) => c.name === "usk_csrf")!.value;
  const authed = await request.newContext({ baseURL: BASE, storageState: await ctx.storageState(), extraHTTPHeaders: { Origin: BASE, "X-CSRF-Token": csrf } });
  await ctx.dispose();
  return authed;
}

/** Pastikan ada template published (spesifikasi admin mungkin belum berjalan). */
export async function ensurePublished() {
  const student = await apiAs("mhs@e2e.example.ac.id");
  const published = await (await student.get("/api/v1/templates/published")).json();
  await student.dispose();
  if (published.length) return;
  const approver = await apiAs("approver@e2e.example.ac.id");
  const admin = await apiAs("admin@e2e.example.ac.id");
  const [g] = await (await approver.get("/api/v1/admin/guidelines")).json();
  for (const r of await (await approver.get(`/api/v1/admin/guidelines/${g.id}/rules`)).json()) {
    if (r.status !== "approved") await approver.post(`/api/v1/admin/guideline-rules/${r.id}/decision`, { data: { action: "approve" } });
  }
  const [t] = await (await admin.get("/api/v1/admin/templates")).json();
  const v = t.versions.find((x: { status: string }) => x.status === "draft");
  expect((await admin.post(`/api/v1/admin/template-versions/${v.id}/submit`)).ok()).toBeTruthy();
  expect((await approver.post(`/api/v1/admin/template-versions/${v.id}/reviews`, { data: { decision: "approve" } })).ok()).toBeTruthy();
  expect((await approver.post(`/api/v1/admin/template-versions/${v.id}/publish`)).ok()).toBeTruthy();
  await approver.dispose();
  await admin.dispose();
}

