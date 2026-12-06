import { expect, test, type Page } from "@playwright/test";
import path from "node:path";
import { ensurePublished } from "./publish-helper";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";
const PDF = path.resolve(__dirname, "../../../template/template TA 2024.pdf");
const RUN = Date.now().toString(36).toUpperCase();
const TITLE = `Peraturan Prodi E2E ${RUN}`;

test.describe.configure({ mode: "serial" });
test.beforeAll(ensurePublished);   // template FMIPA terbit = kerangka yang dapat disalin

async function loginAdmin(page: Page) {
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Email" }).fill("admin@e2e.example.ac.id");
  await page.getByLabel("Password").filter({ visible: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

test("admin mencatat aturan dari PDF peraturan; kutipan diperiksa tanpa AI", async ({ page }) => {
  await loginAdmin(page);
  await page.goto("/admin/guidelines");
  await page.getByRole("button", { name: "Pedoman baru" }).click();
  const dlg = page.getByRole("dialog", { name: "Pedoman baru" });
  await dlg.getByLabel(/^Kode/).fill(`PRODI-E2E-${RUN}`);
  await dlg.getByLabel("Judul", { exact: true }).fill(TITLE);
  await dlg.getByRole("button", { name: "Simpan" }).click();
  await page.getByRole("link", { name: new RegExp(TITLE) }).click();

  // tab pertama: susun dari peraturan
  await expect(page.getByRole("tab", { name: "Susun dari peraturan" })).toHaveAttribute("aria-selected", "true");
  await page.getByLabel("Unggah berkas peraturan").setInputFiles(PDF);
  const sources = page.getByRole("region", { name: "Berkas peraturan" });
  await expect(sources.getByText("template TA 2024.pdf")).toBeVisible();
  await expect(sources.getByText("12 hlm.")).toBeVisible();
  await expect(page.getByTitle("Berkas peraturan")).toBeVisible();     // PDF tampil berdampingan

  // isi aturan: kutipan di halaman yang salah → terdeteksi di halaman lain → halaman diperbaiki saat simpan
  await page.getByRole("button", { name: /Jumlah kata maksimal abstrak/ }).click();
  const form = page.getByRole("form", { name: "Ubah abstract.max_words" });
  await form.getByLabel(/^Nilai menurut peraturan/).fill("250");
  await form.getByLabel("Halaman").fill("3");
  await form.getByLabel(/^Kutipan dari peraturan/).fill("maksimum 250 kata");
  await expect(form.getByText("Ditemukan di halaman lain")).toBeVisible();
  await form.getByRole("button", { name: "Simpan aturan" }).click();
  await expect(form.getByText(/halaman diperbaiki/)).toBeVisible();
  await expect(page.getByRole("button", { name: /Jumlah kata maksimal abstrak/ })).toContainText("250");

  // kutipan karangan ditandai
  await page.getByRole("button", { name: /Jumlah kata kunci minimal/ }).click();
  const kw = page.getByRole("form", { name: "Ubah abstract.keywords_min" });
  await kw.getByLabel(/^Nilai menurut peraturan/).fill("4");
  await kw.getByLabel("Halaman").fill("5");
  await kw.getByLabel(/^Kutipan dari peraturan/).fill("kata kunci minimal sembilan buah");
  await expect(kw.getByText("Kutipan tidak ditemukan")).toBeVisible();
});

test("template baru dari pedoman: salin kerangka FMIPA, aturan tertaut, struktur diubah secara visual", async ({ page }) => {
  await loginAdmin(page);
  await page.goto("/admin/templates");
  await page.getByRole("button", { name: "Template baru" }).click();
  const dlg = page.getByRole("dialog", { name: "Template baru dari peraturan" });
  const guideline = dlg.getByLabel(/^Pedoman/);
  await guideline.selectOption((await guideline.locator("option", { hasText: TITLE }).getAttribute("value"))!);
  await dlg.getByLabel("Nama template").fill(`Skripsi Prodi E2E ${RUN}`);
  const copy = dlg.getByLabel(/^Mulai dari/);
  const fmipa = await copy.locator("option", { hasText: "(published)" }).first().getAttribute("value");
  await copy.selectOption(fmipa!);
  await dlg.getByRole("button", { name: "Buat template" }).click();

  await expect(page).toHaveURL(/\/admin\/template-versions\//);
  await expect(page.getByText(/1 aturan otomatis ditautkan/)).toBeVisible();

  await page.getByRole("tab", { name: /Struktur/ }).click();
  const order = page.getByRole("list", { name: "Urutan bagian" });
  await expect(order.getByText("PENDAHULUAN")).toBeVisible();
  await order.getByRole("button", { name: /PENDAHULUAN/ }).click();
  const details = page.getByRole("group", { name: "Rincian chapter_1" });
  await details.getByLabel("Judul bagian").fill("PENDAHULUAN PRODI");
  await details.getByLabel(/^Dasar di peraturan/).fill("BAB I PENDAHULUAN");

  await page.getByLabel("Tambah bagian").selectOption({ label: "Bab" });
  const added = page.getByRole("group", { name: /Rincian chapter_\d+/ });
  await added.getByLabel("Judul bagian").fill("IMPLEMENTASI");
  await page.getByRole("button", { name: "Simpan struktur" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Struktur tersimpan." })).toBeVisible();

  await page.reload();
  await page.getByRole("tab", { name: /Struktur/ }).click();
  await expect(page.getByRole("list", { name: "Urutan bagian" }).getByText("PENDAHULUAN PRODI")).toBeVisible();
  await expect(page.getByRole("list", { name: "Urutan bagian" }).getByText("IMPLEMENTASI")).toBeVisible();
});

test("aturan FMIPA lama ditautkan ke PDF panduan dan semua kutipannya diperiksa sekaligus", async ({ page }) => {
  await loginAdmin(page);
  await page.goto("/admin/guidelines");
  await page.getByText("Panduan Tugas Akhir dan Tesis FMIPA USK 2024").click();
  await page.getByLabel("Unggah berkas peraturan").setInputFiles(path.resolve(__dirname, "../../../template/_PANDUAN TA-TESIS 2024_Final.pdf"));
  const sources = page.getByRole("region", { name: "Berkas peraturan" });
  await expect(sources.getByText("152 hlm.", { exact: false })).toBeVisible({ timeout: 60_000 });
  await sources.getByRole("button", { name: "Periksa semua kutipan" }).last().click();       // berkas yang baru diunggah
  const summary = sources.getByRole("status");
  await expect(summary).toContainText(/\d+ aturan ditautkan/, { timeout: 60_000 });
  await expect(summary).toContainText("lists.toc_title");              // kutipan data awal yang perlu diperbaiki
  // dijalankan ulang: semuanya sudah tertaut
  await sources.getByRole("button", { name: "Periksa semua kutipan" }).last().click();       // berkas yang baru diunggah
  await expect(summary).toContainText("sudah tertaut");
});
