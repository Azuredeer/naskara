import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";
import { apiAs, ensurePublished } from "./publish-helper";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";
const FIX = path.resolve(__dirname, "../../../fixtures/dummy");
const RENDER = process.env.E2E_RENDER === "1"; // butuh TeX Live (lualatex + biber) di mesin penguji

test.describe.configure({ mode: "serial" });
test.beforeAll(ensurePublished);

async function login(page: Page, email: string) {
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

type Node = { type: string; content?: Node[] };
function stripCitations(n: Node): Node {
  if (n.content) {
    n.content = n.content.filter((c) => c.type !== "citation").map(stripCitations);
    if (n.type === "paragraph" && !n.content.length) delete n.content;
  }
  return n;
}

/** Dokumen lengkap dari fixture FMIPA (sitasi dihapus: pustaka referensi baru tersedia di M6). */
async function completeDocument(): Promise<string> {
  const api = await apiAs("mhs@e2e.example.ac.id");
  const [tpl] = await (await api.get("/api/v1/templates/published")).json();
  const doc = await (await api.post("/api/v1/documents", { data: { template_version_id: tpl.version_id } })).json();
  const asset = await (await api.post(`/api/v1/documents/${doc.id}/assets`, {
    multipart: { file: { name: "a.png", mimeType: "image/png", buffer: readFileSync(path.join(FIX, "assets/ASSET-001.png")) } },
  })).json();
  const content = JSON.parse(readFileSync(path.join(FIX, "document-fmipa.json"), "utf-8").replaceAll("ASSET-001", asset.id));
  for (const s of content.sections) stripCitations(s.content);
  const r = await api.patch(`/api/v1/documents/${doc.id}`, { data: { base_version: doc.head_version, content } });
  expect(r.ok()).toBeTruthy();
  await api.dispose();
  return doc.id;
}

test("admin mengunggah logo dan PDF pedoman", async ({ page }) => {
  await login(page, "admin@e2e.example.ac.id");
  await page.goto("/admin/assets");
  await page.getByLabel("Berlaku untuk").selectOption({ label: "Fakultas — Fakultas Matematika dan Ilmu Pengetahuan Alam" });
  await page.getByLabel("File (PNG/JPEG)").setInputFiles(path.resolve(__dirname, "../../api/seed/assets/usk-logo.jpg"));
  await page.getByRole("button", { name: "Simpan" }).click();
  await expect(page.getByText("Aset tersimpan.")).toBeVisible();
  await expect(page.getByRole("img", { name: "usk-logo" })).toHaveJSProperty("complete", true);

  await page.goto("/admin/guidelines");
  await page.getByText("Panduan Tugas Akhir dan Tesis FMIPA USK 2024").click();
  await page.getByRole("tab", { name: "Info" }).click();
  await page.getByLabel("Unggah PDF pedoman").setInputFiles(path.resolve(__dirname, "../../../template/template TA 2024.pdf"));
  await expect(page.getByRole("link", { name: "Lihat PDF" })).toBeVisible();
});

test("dokumen belum lengkap: diarahkan ke panel kelengkapan", async ({ page }) => {
  const api = await apiAs("mhs@e2e.example.ac.id");
  const [tpl] = await (await api.get("/api/v1/templates/published")).json();
  const doc = await (await api.post("/api/v1/documents", { data: { template_version_id: tpl.version_id } })).json();
  await api.dispose();
  await login(page, "mhs@e2e.example.ac.id");
  await page.goto(`/documents/${doc.id}`);
  await page.getByRole("button", { name: "PDF", exact: true }).click();
  await page.getByRole("button", { name: "Buat pratinjau PDF" }).click();
  await expect(page.getByText("Dokumen belum lengkap untuk PDF final.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Unduh draf PDF" })).toBeEnabled();   // draf tetap tersedia
  await page.getByRole("button", { name: "Buka panel Kelengkapan" }).click();
  await expect(page.getByRole("heading", { name: "Kelengkapan dokumen" })).toBeVisible();
});

test("mahasiswa membuat pratinjau, membuka, dan mengunduh PDF", async ({ page }) => {
  test.skip(!RENDER, "Set E2E_RENDER=1 (butuh TeX Live) untuk menguji render PDF");
  const id = await completeDocument();
  await login(page, "mhs@e2e.example.ac.id");
  await page.goto(`/documents/${id}`);
  await page.getByRole("button", { name: "PDF", exact: true }).click();
  await page.getByRole("button", { name: "Buat pratinjau PDF" }).click();
  const panel = page.locator("aside");
  await expect(panel.getByRole("status")).toContainText("Selesai", { timeout: 150_000 });
  await expect(panel.getByText(/\d+ halaman/)).toBeVisible();

  await panel.getByRole("button", { name: "Buka PDF" }).click();
  const frame = page.getByTitle("Pratinjau PDF");
  await expect(frame).toBeVisible();
  const src = await frame.getAttribute("src");
  const pdf = await page.request.get(src!);
  expect(pdf.headers()["content-type"]).toBe("application/pdf");
  expect((await pdf.body()).subarray(0, 4).toString()).toBe("%PDF");
  await page.keyboard.press("Escape");

  const [download] = await Promise.all([page.waitForEvent("download"), panel.getByRole("link", { name: "Unduh" }).first().click()]);
  expect(download.suggestedFilename()).toMatch(/\.pdf$/);

  // Tanpa perubahan: ekspor memakai hasil yang sama (cache), langsung selesai.
  await panel.getByRole("button", { name: "Ekspor PDF" }).click();
  await expect(panel.getByRole("status")).toContainText("Selesai", { timeout: 10_000 });
  await expect(panel.locator("li").first()).toContainText("Ekspor");
});
