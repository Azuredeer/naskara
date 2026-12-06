import { expect, test, type Page } from "@playwright/test";
import { ensurePublished } from "./publish-helper";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";

test.describe.configure({ mode: "serial" });
test.beforeAll(ensurePublished);

async function login(page: Page, email: string) {
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).not.toHaveURL(/\/login/);
}

const nav = (page: Page) => page.getByRole("navigation", { name: "Bagian dokumen" });
const saved = (page: Page) => expect(page.getByRole("status").first()).toContainText("Tersimpan", { timeout: 20_000 });

test("klik masalah di panel Kelengkapan → pindah bagian dan sorot node", async ({ page }) => {
  await login(page, "mhs@e2e.example.ac.id");
  await page.getByRole("button", { name: "Dokumen baru" }).click();
  await page.getByPlaceholder("Judul tugas akhir").fill("Uji Penyorotan Masalah");
  await page.getByRole("button", { name: "Buat" }).click();
  await expect(page).toHaveURL(/\/documents\//);

  // Subjudul kosong di Bab II
  await nav(page).getByRole("button", { name: "BAB II Tinjauan Kepustakaan", exact: true }).click();
  await page.getByRole("textbox", { name: "TINJAUAN KEPUSTAKAAN" }).click();
  await page.keyboard.press("Control+End");
  await page.keyboard.press("Enter");
  await page.getByLabel("Jenis paragraf").selectOption("1");
  await saved(page);

  // Pindah ke Bab I, lalu tuju masalahnya dari panel
  await nav(page).getByRole("button", { name: "BAB I Pendahuluan", exact: true }).click();
  await page.getByRole("button", { name: "Kelengkapan" }).click();
  const issue = page.getByRole("list", { name: "Perlu dilengkapi" }).getByRole("button", { name: /Ada subjudul yang masih kosong/ });
  await expect(issue).toBeVisible();
  await expect(page.getByText(/h-[0-9a-z]+/)).toHaveCount(0); // id internal tidak tampil
  await issue.click();
  await expect(nav(page).getByRole("button", { name: "BAB II Tinjauan Kepustakaan", exact: true })).toHaveAttribute("aria-current", "true");
  const hl = page.locator(".doc-editor .issue-highlight");
  await expect(hl).toHaveCount(1);
  await expect(hl).toBeInViewport();

  // Mengetik memperbaiki node → sorotan hilang
  await page.keyboard.type("Landasan Teori");
  await expect(hl).toHaveCount(0);

  // Masalah metadata membuka Data dokumen
  await page.getByRole("button", { name: /Nama dekan belum diisi/ }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
});

test("mahasiswa mengirim umpan balik dari editor; super admin menindaklanjuti", async ({ page }) => {
  await login(page, "mhs@e2e.example.ac.id");
  await page.getByRole("link", { name: "Uji Penyorotan Masalah" }).first().click();
  await expect(page).toHaveURL(/\/documents\//);
  await page.getByRole("button", { name: "Umpan balik" }).click();
  const dlg = page.getByRole("dialog", { name: "Kirim umpan balik" });
  await expect(dlg.getByText(/Dokumen yang sedang dibuka/)).toBeVisible();
  await dlg.getByLabel("Ceritakan").fill("Tombol tabel sulit ditemukan saat pertama kali memakai editor.");
  await dlg.getByLabel("Saran").check();
  await dlg.getByRole("button", { name: "Kirim" }).click();
  await expect(dlg.getByText("Terima kasih")).toBeVisible();
  await dlg.getByRole("button", { name: "Selesai" }).click();

  // Admin template tidak melihat menu khusus super admin
  await login(page, "admin@e2e.example.ac.id");
  await page.goto("/admin/guidelines");
  await expect(page.getByRole("link", { name: "Umpan balik" })).toHaveCount(0);

  await login(page, "root@e2e.example.ac.id");
  await page.goto("/admin/feedback");
  const card = page.getByRole("listitem").filter({ hasText: "Tombol tabel sulit ditemukan" });
  await expect(card).toBeVisible();
  await expect(card.getByText("Uji Penyorotan Masalah")).toBeVisible();
  await card.getByLabel("Catatan admin").fill("Akan dibuat petunjuk singkat");
  await card.getByRole("button", { name: "Tandai selesai" }).click();
  await expect(page.getByRole("listitem").filter({ hasText: "Tombol tabel sulit ditemukan" })).toHaveCount(0);
  await page.getByRole("tab", { name: "Selesai" }).click();
  await expect(page.getByRole("listitem").filter({ hasText: "Tombol tabel sulit ditemukan" })).toBeVisible();

  await page.getByRole("link", { name: "Dasbor pilot" }).click();
  await expect(page.getByRole("heading", { name: "Dasbor pilot" })).toBeVisible();
  await expect(page.getByText("Pengguna aktif")).toBeVisible();
  await expect(page.getByRole("img", { name: /Render per hari/ })).toBeVisible();
  await page.getByRole("tab", { name: "30 hari" }).click();
  await expect(page.getByRole("cell").first()).toBeVisible();
});

test("login dikunci sementara setelah percobaan gagal berulang", async ({ page }) => {
  await page.context().clearCookies();
  await page.goto("/login");
  const email = `kunci-${Date.now()}@e2e.example.ac.id`;
  for (let i = 0; i < 5; i++) {
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill("salah-salah-salah");
    await page.getByRole("button", { name: "Masuk" }).click();
    await expect(page.getByText("Email atau password salah.")).toBeVisible();
  }
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page.getByText(/Terlalu banyak percobaan login gagal\. Coba lagi dalam \d+ menit\./)).toBeVisible();
});
