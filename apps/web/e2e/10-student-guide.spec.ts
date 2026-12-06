import { expect, test, type Page } from "@playwright/test";
import { ensurePublished } from "./publish-helper";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";

test.beforeAll(ensurePublished);

async function newDocument(page: Page) {
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByLabel("Email").fill("mhs@e2e.example.ac.id");
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  await page.getByRole("button", { name: "Dokumen baru" }).click();
  await page.getByPlaceholder("Judul tugas akhir").fill("Uji Panduan Bagian");
  await page.getByRole("button", { name: "Buat" }).click();
  await expect(page).toHaveURL(/\/documents\//);
}

test("bagian dikelompokkan dengan nama sederhana; halaman otomatis menampilkan data yang dibutuhkan", async ({ page }) => {
  await newDocument(page);
  const nav = page.getByRole("navigation", { name: "Bagian dokumen" });
  for (const group of ["Halaman awal", "Isi (bab)", "Bagian akhir"]) await expect(nav.getByText(group, { exact: true })).toBeVisible();

  await nav.getByRole("button", { name: /^Halaman pengesahan/ }).click();
  await expect(page.getByRole("heading", { name: "Halaman pengesahan" })).toBeVisible();
  const data = page.getByRole("region", { name: "Data yang dibutuhkan" });
  await expect(data).toContainText("belum diisi");                       // pembimbing, dekan, ... belum ada
  await data.getByRole("button", { name: "Isi data dokumen" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");

  await nav.getByRole("button", { name: "Abstrak", exact: true }).click();
  await page.getByText("Panduan bagian ini").click();                          // panduan terlipat
  await expect(page.getByRole("note", { name: "Panduan bagian" })).toContainText("kata");
});

test("daftar isi hidup: subjudul bernomor, bisa diubah langsung dan dibuka", async ({ page }) => {
  await newDocument(page);
  const nav = page.getByRole("navigation", { name: "Bagian dokumen" });
  await nav.getByRole("button", { name: /^Daftar isi/ }).click();
  const toc = page.getByRole("region", { name: "Daftar isi" });
  await expect(toc).toContainText("BAB I");
  await expect(toc).toContainText("PENDAHULUAN");
  const first = toc.getByRole("textbox", { name: "Judul subjudul 1.1" });
  await expect(first).toHaveValue("Latar Belakang");
  await first.fill("Latar Belakang Penelitian");
  await expect(page.getByRole("status").first()).toContainText("Tersimpan", { timeout: 15_000 });
  await toc.getByRole("button", { name: "Buka Latar Belakang Penelitian" }).click();
  await expect(page.getByRole("textbox", { name: "PENDAHULUAN" }).getByText("Latar Belakang Penelitian")).toBeVisible();

  // pratinjau langsung di samping editor mengikuti ketikan
  await page.getByRole("button", { name: "Preview", exact: true }).click();   // pratinjau dibuka bila perlu
  const preview = page.getByRole("region", { name: "Preview halaman" });
  await expect(preview).toContainText("BAB I");
  await expect(preview).toContainText("1.1");
  const editor = page.getByRole("textbox", { name: "PENDAHULUAN" });
  await editor.click();
  await page.keyboard.press("Control+End");
  await page.keyboard.type("Kalimat pratinjau langsung.");
  await expect(preview).toContainText("Kalimat pratinjau langsung.");
});

test("sidebar: kelompok bisa ditutup, bab menampilkan subjudul yang bisa diklik", async ({ page }) => {
  await newDocument(page);
  const nav = page.getByRole("navigation", { name: "Bagian dokumen" });
  const front = nav.getByRole("button", { name: /^Halaman awal/ });
  await expect(front).toHaveAttribute("aria-expanded", "true");
  await front.click();
  await expect(front).toHaveAttribute("aria-expanded", "false");
  await expect(nav.getByRole("button", { name: /^Halaman pengesahan/ })).toHaveCount(0);
  await front.click();                                                   // dibuka lagi
  await expect(nav.getByRole("button", { name: /^Halaman pengesahan/ })).toBeVisible();

  await nav.getByRole("button", { name: "Tampilkan subjudul BAB I Pendahuluan" }).click();
  const subs = nav.getByRole("list", { name: "Subjudul Pendahuluan" });
  await expect(subs.getByRole("button").first()).toBeVisible();
  await subs.getByRole("button").first().click();
  await expect(page.getByRole("heading", { name: "PENDAHULUAN" })).toBeVisible();
});

test("preview seluruh dokumen: halaman judul sampai biodata, klik halaman membuka bagiannya", async ({ page }) => {
  await newDocument(page);
  await page.getByRole("button", { name: "Preview", exact: true }).click();
  const preview = page.getByRole("region", { name: "Preview halaman" });
  for (const text of ["PENGESAHAN", "PERNYATAAN BEBAS PLAGIASI", "DAFTAR ISI", "BAB I", "BIODATA"]) {
    await expect(preview).toContainText(text);
  }
  await expect(preview).toContainText(/DAFTAR (KEPUSTAKAAN|PUSTAKA)/);
  // klik halaman BIODATA → bagian Biodata terbuka di editor
  await preview.getByRole("button", { name: /klik untuk membuka/ }).last().click();
  await expect(page.getByRole("textbox", { name: "BIODATA" })).toBeVisible();
  // daftar bagian bisa disembunyikan/ditampilkan
  await page.getByRole("button", { name: "Bagian", exact: true }).click();
  const nav = page.getByRole("navigation", { name: "Bagian dokumen" });
  await expect(nav).toBeVisible();
});
