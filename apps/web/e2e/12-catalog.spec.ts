import { expect, test } from "@playwright/test";
import { ensurePublished } from "./publish-helper";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";
test.beforeAll(ensurePublished);

test("katalog template terbuka tanpa login; 'Pakai template ini' → masuk → dialog dokumen baru terpilih", async ({ page }) => {
  await page.context().clearCookies();
  await page.goto("/templates");
  await expect(page.getByRole("heading", { name: "Katalog template" })).toBeVisible();
  const use = page.getByRole("link", { name: /^Pakai template / }).first();
  await expect(use).toBeVisible();
  await page.getByLabel("Cari template").fill("zzz-tidak-ada");
  await expect(page.getByText("Tidak ada template yang cocok")).toBeVisible();
  await page.getByLabel("Cari template").fill("");
  await page.getByLabel("Cari template").fill("informatika");                  // pencarian nama prodi
  await expect(page.getByRole("link", { name: /^Pakai template / }).first()).toBeVisible();
  await page.getByLabel("Cari template").fill("");

  await use.click();
  await expect(page).toHaveURL(/\/login\?next=/);
  await page.getByLabel("Email").fill("mhs@e2e.example.ac.id");
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/dashboard\?template=/);
  const dialog = page.getByRole("dialog", { name: "Dokumen baru" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByLabel("Template")).not.toHaveValue("");
});
