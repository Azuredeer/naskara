import { expect, test } from "@playwright/test";
import { ensurePublished } from "./publish-helper";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";
const OUT = process.env.SHOT_DIR;
test.beforeAll(ensurePublished);

test("Ctrl+K melompat ke bagian; Ctrl+S menyimpan; bagian bertulisan diberi tanda selesai", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 860 });
  await page.goto("/login");
  await page.getByLabel("Email").fill("mhs@e2e.example.ac.id");
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await page.getByRole("button", { name: "Dokumen baru" }).click();
  await page.getByPlaceholder("Judul tugas akhir").fill("Uji Pintasan");
  await page.getByRole("button", { name: "Buat", exact: true }).click();
  await expect(page).toHaveURL(/\/documents\//);
  await expect(page.getByRole("navigation", { name: "Bagian dokumen" })).toBeVisible();   // editor siap

  await page.keyboard.press("Control+k");
  const palette = page.getByRole("dialog", { name: "Cari bagian atau perintah" });
  await palette.getByRole("textbox").fill("metode");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "METODE PENELITIAN" })).toBeVisible();

  const editor = page.getByRole("textbox", { name: "METODE PENELITIAN" });
  await editor.click();
  await page.keyboard.press("Control+End");
  await page.keyboard.type("Penelitian dilakukan di laboratorium.");
  await page.keyboard.press("Control+s");
  await expect(page.getByRole("status").first()).toContainText("Tersimpan", { timeout: 15_000 });
  await expect(page.getByRole("navigation", { name: "Bagian dokumen" }).getByRole("button", { name: "BAB III Metode Penelitian", exact: true })).toBeVisible();
  if (OUT) await page.screenshot({ path: `${OUT}/s-editor.png` });

  // Progres kelengkapan: editor & kartu dashboard memakai hitungan yang sama
  await expect(page.getByRole("button", { name: /Lengkap \d+%/ })).toBeVisible();
  await page.goto("/dashboard");
  const bar = page.getByRole("progressbar", { name: "Kelengkapan Uji Pintasan" }).first();
  await expect(bar).toBeVisible();
  expect(Number(await bar.getAttribute("aria-valuenow"))).toBeGreaterThan(0);
  if (OUT) await page.screenshot({ path: `${OUT}/s-dashboard-progress.png` });
});

test("area menulis: kertas di tengah, panduan dilipat, mode fokus menyembunyikan sidebar", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill("mhs@e2e.example.ac.id");
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await page.getByRole("button", { name: "Dokumen baru" }).click();
  await page.getByPlaceholder("Judul tugas akhir").fill("Uji Kertas");
  await page.getByRole("button", { name: "Buat", exact: true }).click();
  const nav = page.getByRole("navigation", { name: "Bagian dokumen" });
  await nav.getByRole("button", { name: "BAB I Pendahuluan", exact: true }).click();
  await expect(page.getByRole("heading", { name: "PENDAHULUAN" })).toBeVisible();
  await expect(page.getByRole("note", { name: "Panduan bagian" })).toBeHidden();       // terlipat
  await page.getByText("Panduan bagian ini").click();
  await expect(page.getByRole("note", { name: "Panduan bagian" })).toBeVisible();
  await page.getByRole("button", { name: "Fokus" }).click();
  await expect(nav).toBeHidden();
  await page.getByRole("button", { name: "Keluar fokus" }).click();
  await expect(nav).toBeVisible();
});
