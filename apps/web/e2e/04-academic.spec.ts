import { expect, test, type Page } from "@playwright/test";
import { ensurePublished } from "./publish-helper";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";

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

const status = (page: Page) => page.getByRole("status").first();
const saved = (page: Page) => expect(status(page)).toContainText("Tersimpan", { timeout: 20_000 });
const editor = (page: Page) => page.getByRole("textbox", { name: "TINJAUAN PUSTAKA" });

async function endOfEditor(page: Page) {
  await editor(page).click();
  await page.keyboard.press("Control+End");
}

let docUrl = "";

test("persamaan, sitasi, tabel bernomor, referensi silang, catatan kaki", async ({ page }) => {
  await login(page);
  await page.getByRole("button", { name: "Dokumen baru" }).click();
  await page.getByPlaceholder("Judul tugas akhir").fill("Uji Komponen Akademik");
  await page.getByRole("button", { name: "Buat" }).click();
  await expect(page).toHaveURL(/\/documents\//);
  docUrl = page.url();

  // Nomor subjudul bab I tampil di editor
  await page.getByRole("navigation", { name: "Bagian dokumen" }).getByRole("button", { name: "BAB I Pendahuluan", exact: true }).click();
  await expect(page.getByRole("main").getByText("BAB I", { exact: true })).toBeVisible();
  await expect(page.locator(".heading-number").first()).toHaveText(/1\.1/);

  await page.getByRole("navigation", { name: "Bagian dokumen" }).getByRole("button", { name: "BAB II Tinjauan Pustaka", exact: true }).click();
  await endOfEditor(page);
  await page.keyboard.type("Rata-rata dihitung dengan persamaan berikut.");

  // Persamaan: perintah berbahaya ditolak, yang sah diterima, dirender KaTeX dan diberi nomor
  await page.getByRole("button", { name: "Menu sisipkan" }).click();
  await page.getByRole("button", { name: "Sisipkan persamaan" }).click();
  const latex = page.getByLabel("Persamaan (LaTeX)");
  await latex.fill("\\input{/etc/passwd}");
  await expect(page.getByRole("alert").filter({ hasText: "input" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Selesai" })).toBeDisabled();
  // Palet simbol: klik menyisipkan LaTeX di posisi kursor (tanpa harus hafal)
  await latex.fill("");
  await page.getByRole("button", { name: "Sisipkan Pecahan" }).click();
  await expect(latex).toHaveValue("\\frac{}{}");
  await page.getByRole("tab", { name: "Huruf Yunani" }).click();
  await page.getByRole("button", { name: "Sisipkan alpha" }).click();
  await expect(latex).toHaveValue(/\\alpha/);
  await latex.fill("\\bar{x} = \\frac{1}{n} \\sum_{i=1}^{n} x_i");
  await expect(page.getByRole("button", { name: "Selesai" })).toBeEnabled();
  await page.getByRole("button", { name: "Selesai" }).click();
  await expect(page.locator(".equation-node .katex")).toBeVisible();
  await saved(page);
  await expect(page.locator(".equation-number")).toHaveText("(2.1)");

  // Sitasi: tambah referensi dari dialog lalu sisipkan
  await endOfEditor(page);
  await page.keyboard.type("Menurut ");
  await page.getByRole("button", { name: "Sisipkan sitasi" }).click();
  const dlg = page.getByRole("dialog", { name: "Sisipkan sitasi" });
  await dlg.getByRole("tab", { name: "Tambah / tempel dari Google Scholar" }).click();
  await dlg.getByLabel("Tahun").fill("2002");
  await dlg.getByLabel("Judul").fill("Contoh artikel dua penulis");
  await dlg.getByLabel(/Penulis/).fill("Kim, J.\nLee, S.");
  await dlg.getByLabel("Nama jurnal").fill("Jurnal Contoh");
  await dlg.getByLabel(/Halaman/).first().fill("10-20");
  await dlg.getByRole("button", { name: "Simpan & pilih" }).click();
  await expect(dlg.getByText("Preview: (Kim and Lee, 2002)")).toBeVisible();
  await dlg.getByLabel("Bentuk sitasi").selectOption("narrative");
  await expect(dlg.getByText("Preview: Kim and Lee (2002)")).toBeVisible();
  await dlg.getByRole("button", { name: "Sisipkan" }).click();
  await expect(page.locator(".citation-chip")).toHaveText("Kim and Lee (2002)");

  // Halaman Daftar pustaka di editor langsung menampilkan referensi yang dikutip
  await page.getByRole("navigation", { name: "Bagian dokumen" }).getByRole("button", { name: /^Daftar pustaka/ }).click();
  await expect(page.getByRole("region", { name: "Referensi dikutip" })).toContainText("Contoh artikel dua penulis");
  await page.getByRole("region", { name: "Referensi dikutip" }).getByRole("button", { name: /dikutip di/ }).first().click();

  // Tabel bernomor
  await endOfEditor(page);
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Menu sisipkan" }).click();
  await page.getByRole("button", { name: "Sisipkan tabel" }).click();
  await page.getByRole("dialog").getByLabel("Judul tabel").fill("Data uji");
  await page.getByRole("dialog").getByRole("button", { name: "Sisipkan" }).click();
  await page.keyboard.type("Sampel");
  await saved(page);
  await expect(page.locator(".table-caption").first()).toHaveText("Tabel 2.1. Data uji");

  // Referensi silang ke tabel & catatan kaki
  await endOfEditor(page);
  await page.keyboard.press("ArrowDown");
  await page.keyboard.type("Lihat ");
  await page.getByRole("button", { name: "Menu sisipkan" }).click();
  await page.getByRole("button", { name: "Sisipkan referensi silang" }).click();
  const xdlg = page.getByRole("dialog", { name: "Sisipkan referensi silang" });
  await xdlg.getByRole("button", { name: /Tabel 2\.1/ }).click();
  await expect(page.locator(".crossref-chip")).toHaveText("Tabel 2.1");
  await page.getByRole("button", { name: "Menu sisipkan" }).click();
  await page.getByRole("button", { name: "Sisipkan catatan kaki" }).click();
  await page.getByRole("dialog").getByLabel("Isi catatan kaki").fill("Data diambil tahun 2025.");
  await page.getByRole("dialog").getByRole("button", { name: "Simpan" }).click();
  await expect(page.locator(".footnote-chip")).toBeVisible();
  await saved(page);

  // Tersimpan setelah dimuat ulang
  await page.reload();
  await page.getByRole("navigation", { name: "Bagian dokumen" }).getByRole("button", { name: "BAB II Tinjauan Pustaka", exact: true }).click();
  await expect(page.locator(".citation-chip")).toHaveText("Kim and Lee (2002)");
  await expect(page.locator(".crossref-chip")).toHaveText("Tabel 2.1");
  await expect(page.locator(".equation-number")).toHaveText("(2.1)");
  await expect(page.locator(".footnote-chip")).toHaveAttribute("title", /Data diambil tahun 2025/);
});

test("tabel tanpa nomor untuk biodata", async ({ page }) => {
  await login(page);
  await page.goto(docUrl);
  await page.getByRole("navigation", { name: "Bagian dokumen" }).getByRole("button", { name: "Biodata", exact: true }).click();
  await page.getByRole("textbox", { name: "BIODATA" }).click();
  await page.getByRole("button", { name: "Menu sisipkan" }).click();
  await page.getByRole("button", { name: "Sisipkan tabel" }).click();
  await page.getByRole("dialog").getByLabel("Judul tabel").fill("sementara");
  await page.getByRole("dialog").getByRole("button", { name: "Sisipkan" }).click();
  await page.getByRole("button", { name: "Atur tabel" }).click();
  await page.getByLabel("Tabel tanpa nomor").check();
  await expect(page.getByLabel("Judul tabel")).toBeDisabled(); // judul diabaikan untuk tabel tanpa nomor
  await expect(page.locator(".table-caption-plain")).toBeVisible();
  await saved(page);
});

test("referensi yang dikutip tidak dapat dihapus dari pustaka", async ({ page }) => {
  await login(page);
  await page.getByRole("link", { name: "Pustaka referensi" }).click();
  await expect(page.getByText(/Contoh artikel dua penulis/)).toBeVisible();
  page.on("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Hapus" }).click();
  await expect(page.getByText(/masih dikutip/)).toBeVisible();
});
