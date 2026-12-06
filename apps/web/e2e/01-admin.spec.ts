import { expect, test, type Page } from "@playwright/test";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";

async function login(page: Page, email: string) {
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

// Alur berurutan: satu database untuk seluruh skenario.
test.describe.configure({ mode: "serial" });

test("mahasiswa tidak dapat membuka admin", async ({ page }) => {
  await login(page, "mhs@e2e.example.ac.id");
  await expect(page.getByRole("link", { name: "Admin", exact: true })).toHaveCount(0);
  await page.goto("/admin/guidelines");
  await expect(page).toHaveURL(/\/dashboard/);
});

test("admin melihat pedoman FMIPA dengan 85 aturan diekstrak", async ({ page }) => {
  await login(page, "admin@e2e.example.ac.id");
  await page.getByRole("link", { name: "Admin", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Pedoman" })).toBeVisible();
  await expect(page.getByText("FMIPA-USK-2024", { exact: true })).toBeVisible();
  await expect(page.getByText("Diekstrak 85")).toBeVisible();
  await page.getByText("Panduan Tugas Akhir dan Tesis FMIPA USK 2024").click();
  await expect(page.getByRole("tab", { name: "Susun dari peraturan" })).toHaveAttribute("aria-selected", "true");
  await page.getByRole("tab", { name: "Daftar & verifikasi (85)" }).click();
  // Admin tidak punya tombol verifikasi (peran approver)
  await expect(page.getByRole("button", { name: "Setujui", exact: true })).toHaveCount(0);
  await page.getByRole("tab", { name: /Isu & konflik/ }).click();
  await expect(page.getByText("K13", { exact: true })).toBeVisible();
});

test("approver memverifikasi satu aturan lalu menyetujui semua", async ({ page }) => {
  await login(page, "approver@e2e.example.ac.id");
  await page.goto("/admin/guidelines");
  await page.getByText("Panduan Tugas Akhir dan Tesis FMIPA USK 2024").click();
  await page.getByPlaceholder("Cari kunci, kode, kutipan…").fill("page.margin_left");
  const row = page.getByRole("row").filter({ hasText: "page.margin_left" });
  await expect(row.getByText("3,5 cm")).toBeVisible();
  await row.getByRole("button", { name: "Verifikasi" }).click();
  await expect(row.getByText("Terverifikasi")).toBeVisible();
  await expect(row.getByText(/oleh Approver Template/)).toBeVisible();

  await page.getByPlaceholder("Cari kunci, kode, kutipan…").fill("");
  page.on("dialog", (d) => d.accept());
  await page.getByLabel("Pilih semua yang dapat diproses").check();
  await page.getByRole("button", { name: /Setujui terpilih \(85\)/ }).click();
  await expect(page.getByText("85 aturan diproses.")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText("Disetujui 85")).toBeVisible();
});

test("admin mengajukan template, approver menyetujui dan menerbitkan", async ({ page }) => {
  await login(page, "admin@e2e.example.ac.id");
  await page.goto("/admin/templates");
  await page.getByRole("link", { name: /v0\.3\.0/ }).click();
  await expect(page.getByText("Siap terbit")).toBeVisible();
  await page.getByRole("button", { name: "Ajukan review" }).click();
  await expect(page.getByText("Dalam review").first()).toBeVisible();
  await expect(page.getByText(/pembuat versi tidak boleh me-review/)).toHaveCount(0); // versi seed dibuat CLI
  const url = page.url();

  await login(page, "approver@e2e.example.ac.id");
  await page.goto(url);
  page.on("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Setujui", exact: true }).click();
  await expect(page.getByRole("tab", { name: "Riwayat review (1)" })).toBeVisible();
  await page.getByRole("button", { name: "Terbitkan" }).click();
  await expect(page.getByText("Terbit", { exact: true }).first()).toBeVisible();
  await expect(page.getByText(/isinya beku/)).toBeVisible();
  await expect(page.getByText(/hash [0-9a-f]{12}…/)).toBeVisible();
});

test("versi terbit tidak bisa diubah; versi baru berupa draft", async ({ page }) => {
  await login(page, "admin@e2e.example.ac.id");
  await page.goto("/admin/templates");
  await expect(page.getByRole("button", { name: "Ubah" })).toHaveCount(0);
  await page.getByRole("button", { name: "Versi baru" }).click();
  await page.getByRole("button", { name: "Buat draft" }).click();
  await expect(page).toHaveURL(/template-versions/);
  await expect(page.getByText("v0.4.0")).toBeVisible();
  await expect(page.getByText("Draft", { exact: true }).first()).toBeVisible();
  await expect(page.getByRole("button", { name: "Ubah" }).first()).toBeVisible();
});

test("super admin mengelola organisasi dan peran", async ({ page }) => {
  await login(page, "root@e2e.example.ac.id");
  await page.goto("/admin/org");
  await expect(page.locator("section").filter({ hasText: "Struktur saat ini" }).getByText("Fakultas Matematika dan Ilmu Pengetahuan Alam")).toBeVisible();
  const prodi = page.locator("section").filter({ hasText: "Tambah prodi" });
  await prodi.getByLabel("Kode").fill("UJI");
  await prodi.getByLabel("Nama").fill("Prodi Uji E2E");
  await prodi.getByRole("button", { name: "Tambah" }).click();
  await expect(page.getByText("Prodi Uji E2E ditambahkan.")).toBeVisible();

  await page.goto("/admin/users");
  const row = page.getByRole("row").filter({ hasText: "mhs@e2e.example.ac.id" });
  await row.getByRole("button", { name: "Beri peran" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Peran").selectOption("reviewer");
  await dialog.getByRole("button", { name: "Simpan" }).click();
  await expect(row.getByText("Reviewer")).toBeVisible();
});
