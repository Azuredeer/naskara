import { expect, test, type Page } from "@playwright/test";
import { ensurePublished } from "./publish-helper";
import path from "node:path";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";
const IMAGE = path.resolve(__dirname, "../../../fixtures/dummy/assets/ASSET-001.png");

test.describe.configure({ mode: "serial" });

test.beforeAll(ensurePublished);

async function login(page: Page) {
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByLabel("Email").fill("mhs@e2e.example.ac.id");
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

const status = (page: Page) => page.getByRole("status");
const saved = (page: Page) => expect(status(page)).toContainText("Tersimpan", { timeout: 15_000 });

async function openSection(page: Page, name: string) {
  await page.getByRole("navigation", { name: "Bagian dokumen" }).getByRole("button", { name, exact: true }).click();
}

async function typeAtEnd(page: Page, editorLabel: string, text: string) {
  const editor = page.getByRole("textbox", { name: editorLabel });
  await editor.click();
  await page.keyboard.press("Control+End");
  await page.keyboard.press("Enter");
  await page.keyboard.type(text);
}

let docUrl = "";

test("mahasiswa membuat dokumen dari template terbit; ketikan tersimpan setelah dimuat ulang", async ({ page }) => {
  await login(page);
  await page.getByRole("button", { name: "Dokumen baru" }).click();
  await page.getByPlaceholder("Judul tugas akhir").fill("Pengaruh Suhu terhadap Pertumbuhan Uji");
  await page.getByRole("button", { name: "Buat" }).click();
  await expect(page).toHaveURL(/\/documents\//);
  docUrl = page.url();
  const nav = page.getByRole("navigation", { name: "Bagian dokumen" });
  await expect(nav.getByRole("button", { name: "BAB I Pendahuluan", exact: true })).toBeVisible();
  await expect(nav.getByRole("button", { name: /^Halaman judul/ })).toBeVisible();

  await openSection(page, "BAB I Pendahuluan");
  await expect(page.getByRole("heading", { name: "PENDAHULUAN" })).toBeVisible();
  await expect(page.getByRole("textbox", { name: "PENDAHULUAN" }).getByText("Latar Belakang")).toBeVisible();
  await typeAtEnd(page, "PENDAHULUAN", "Kalimat uji yang harus tersimpan.");
  await saved(page);

  await page.reload();
  await openSection(page, "BAB I Pendahuluan");
  await expect(page.getByRole("textbox", { name: "PENDAHULUAN" }).getByText("Kalimat uji yang harus tersimpan.")).toBeVisible();
});

test("menyisipkan tabel berjudul dan gambar; judul gambar wajib", async ({ page }) => {
  await login(page);
  await page.goto(docUrl);
  await openSection(page, "BAB III Metode Penelitian");
  await page.getByRole("textbox", { name: "METODE PENELITIAN" }).click();
  await page.keyboard.press("Control+End");

  await page.getByRole("button", { name: "Menu sisipkan" }).click();

  await page.getByRole("button", { name: "Sisipkan tabel" }).click();
  const tdialog = page.getByRole("dialog");
  await tdialog.getByLabel("Judul tabel").fill("Alat dan bahan uji");
  await tdialog.getByRole("button", { name: "Sisipkan" }).click();
  await expect(page.locator(".table-caption")).toHaveText(/^Tabel (…|[0-9.]+). Alat dan bahan uji$/);
  await page.keyboard.type("Termometer");
  // Lebar tabel bisa diatur (PDF mengikuti, tidak melewati margin)
  await page.getByLabel("Lebar tabel").selectOption("0.75");
  await expect(page.locator(".doc-editor table[data-width='0.75']")).toBeVisible();
  await saved(page);
  // Tabel langsung masuk halaman Daftar tabel di editor
  await page.getByRole("navigation", { name: "Bagian dokumen" }).getByRole("button", { name: /^Daftar tabel/ }).click();
  await expect(page.getByRole("region", { name: "Daftar tabel" })).toContainText("Alat dan bahan uji");
  await openSection(page, "BAB III Metode Penelitian");
  await page.getByRole("textbox", { name: "METODE PENELITIAN" }).click();
  await page.keyboard.press("Control+End");

  await page.getByRole("button", { name: "Menu sisipkan" }).click();

  await page.getByRole("button", { name: "Sisipkan gambar" }).click();
  const idialog = page.getByRole("dialog");
  await idialog.getByLabel(/Unggah gambar baru/).setInputFiles(IMAGE);
  await expect(idialog.getByRole("button", { name: /Pilih/ })).toBeVisible();
  await idialog.getByLabel("Judul gambar").fill("Diagram alir uji");
  await idialog.getByRole("button", { name: "Sisipkan" }).click();
  const fig = page.locator(".figure-node");
  await expect(fig.locator("img")).toBeVisible();
  await expect(fig.locator("img")).toHaveJSProperty("complete", true);
  await saved(page);

  // Judul gambar dikosongkan -> tidak dikirim ke server, pengguna diberi tahu.
  await fig.getByLabel("Judul gambar").fill("");
  await expect(status(page)).toContainText("Isi judul gambar", { timeout: 10_000 });
  await fig.getByLabel("Judul gambar").fill("Diagram alir uji");
  await saved(page);
});

test("data dokumen & panel kelengkapan", async ({ page }) => {
  await login(page);
  await page.goto(docUrl);
  await page.getByRole("button", { name: "Kelengkapan" }).click();
  const aside = page.locator("aside");
  await expect(aside.getByText(/Nama dekan belum diisi/)).toBeVisible();

  await page.getByRole("button", { name: "Data dokumen", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel(/Dekan — nama/).fill("Prof. Dekan Uji");
  await dialog.getByLabel("Kata kunci (Indonesia)").fill("suhu, pertumbuhan, uji, sampel");
  await dialog.getByRole("button", { name: "Simpan data" }).click();
  await saved(page);
  await aside.getByRole("button", { name: "Periksa ulang" }).click();
  await expect(aside.getByText(/Nama dekan belum diisi/)).toHaveCount(0);
});

test("konflik dua tab: pengguna memilih versi tersimpan", async ({ page, context }) => {
  await login(page);
  await page.goto(docUrl);
  const other = await context.newPage();
  await other.goto(docUrl);
  await openSection(other, "BAB V Kesimpulan dan Saran");
  await typeAtEnd(other, "KESIMPULAN DAN SARAN", "Ditulis dari tab kedua.");
  await saved(other);

  await openSection(page, "BAB V Kesimpulan dan Saran");
  await typeAtEnd(page, "KESIMPULAN DAN SARAN", "Ditulis dari tab pertama.");
  const dialog = page.getByRole("dialog", { name: "Dokumen diubah di tempat lain" });
  await expect(dialog).toBeVisible({ timeout: 15_000 });
  await dialog.getByRole("button", { name: "Muat versi tersimpan" }).click();
  await expect(page.getByRole("main").getByText("Ditulis dari tab kedua.")).toBeVisible();
  await expect(page.getByText("Ditulis dari tab pertama.")).toHaveCount(0);
  await saved(page);
  await other.close();
});

test("riwayat revisi: simpan lalu pulihkan", async ({ page }) => {
  await login(page);
  await page.goto(docUrl);
  page.on("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Riwayat" }).click();
  const aside = page.locator("aside");
  await aside.getByRole("button", { name: "Simpan revisi sekarang" }).click();
  const top = aside.locator("li").first();
  await expect(top).toContainText("Disimpan manual");

  await openSection(page, "BAB IV Hasil dan Pembahasan");
  await typeAtEnd(page, "HASIL DAN PEMBAHASAN", "Teks yang akan dibatalkan.");
  await saved(page);
  await top.getByRole("button", { name: "Pulihkan" }).click();
  await expect(page.getByText("Teks yang akan dibatalkan.")).toHaveCount(0);
  await expect(aside.locator("li").first()).toContainText("Sebelum pemulihan");
  await saved(page);
});

test("server gagal: perubahan disimpan di perangkat dan dapat dipulihkan", async ({ page }) => {
  await login(page);
  await page.goto(docUrl);
  await page.route("**/api/v1/documents/*", (route) => (route.request().method() === "PATCH" ? route.abort() : route.continue()));
  await openSection(page, "BAB II Tinjauan Kepustakaan");
  await typeAtEnd(page, "TINJAUAN KEPUSTAKAAN", "Ditulis saat jaringan putus.");
  await expect(status(page)).toContainText("mencoba lagi", { timeout: 15_000 });

  await page.unroute("**/api/v1/documents/*");
  page.on("dialog", (d) => d.accept()); // peringatan beforeunload
  await page.goto(docUrl);
  await expect(page.getByText("Ada perubahan yang belum tersimpan di perangkat ini")).toBeVisible();
  await page.getByRole("button", { name: "Pulihkan", exact: true }).click();
  await openSection(page, "BAB II Tinjauan Kepustakaan");
  await expect(page.getByRole("main").getByText("Ditulis saat jaringan putus.")).toBeVisible();
  await saved(page);
});
