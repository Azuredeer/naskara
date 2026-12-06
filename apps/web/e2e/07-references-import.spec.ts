import { expect, test, type Page } from "@playwright/test";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";

const BIB = `@article{kim2002,
  author = {Kim, Jae and Lee, S.},
  title = {Analisis {DNA} pada Tanaman},
  journal = {Jurnal Fisika},
  year = {2002}, volume = {12}, pages = {10--20},
  doi = {10.1234/e2e.import.2002}
}
@book{buku2010, author = {Rahman, Abdul}, title = {Statistika Dasar}, publisher = {Syiah Kuala University Press}, year = 2010}
@patent{p1, author = {X, Y}, title = {Paten}, year = {2020}}
`;

async function register(page: Page) {
  await page.context().clearCookies();
  await page.goto("/register");
  await page.getByRole("textbox", { name: "Nama lengkap" }).fill("Pengimpor Referensi");
  await page.getByRole("textbox", { name: "Email" }).fill(`impor-${Date.now()}@e2e.example.ac.id`);
  await page.getByLabel("Password").filter({ visible: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Daftar" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

test("impor BibTeX: pratinjau berstatus → impor yang dipilih → duplikat dilewati", async ({ page }) => {
  await register(page);
  await page.goto("/references");
  await page.getByRole("button", { name: "Impor BibTeX" }).click();
  const dlg = page.getByRole("dialog", { name: "Impor dari BibTeX" });
  await dlg.getByLabel("Teks BibTeX").fill(BIB);
  await dlg.getByRole("button", { name: "Periksa" }).click();

  await expect(dlg.getByText("2 siap diimpor")).toBeVisible();
  await expect(dlg.getByText("1 tidak dapat diimpor")).toBeVisible();
  await expect(dlg.getByText(/jenis @patent belum didukung/)).toBeVisible();
  await expect(dlg.getByRole("checkbox", { name: "Impor p1" })).toBeDisabled();
  await dlg.getByRole("button", { name: "Impor 2 referensi" }).click();
  await expect(dlg.getByRole("status")).toContainText("2 referensi berhasil diimpor");
  await dlg.getByRole("button", { name: "Tutup" }).first().click();

  const list = page.getByRole("listitem").filter({ hasText: "Analisis DNA pada Tanaman" });
  await expect(list).toContainText("doi:10.1234/e2e.import.2002");
  await expect(page.getByRole("listitem").filter({ hasText: "Statistika Dasar" })).toBeVisible();

  // Impor ulang berkas yang sama: semuanya terdeteksi sudah ada
  await page.getByRole("button", { name: "Impor BibTeX" }).click();
  await dlg.getByLabel("Teks BibTeX").fill(BIB);
  await dlg.getByRole("button", { name: "Periksa" }).click();
  await expect(dlg.getByText("0 siap diimpor")).toBeVisible();
  await expect(dlg.getByText("2 sudah ada")).toBeVisible();
  await expect(dlg.getByRole("button", { name: "Impor 0 referensi" })).toBeDisabled();
});

test("pencarian DOI menampilkan pesan jelas bila tidak diaktifkan server", async ({ page }) => {
  await register(page);
  await page.goto("/references");
  await page.getByRole("button", { name: "Tambah referensi" }).click();
  const dlg = page.getByRole("dialog", { name: "Tambah referensi" });
  await dlg.getByLabel("Kutipan yang ditempel").fill("10.1234/apa-saja");
  await expect(dlg.getByText("Terdeteksi: DOI")).toBeVisible();
  await dlg.getByRole("button", { name: "Isi otomatis" }).click();
  await expect(dlg.getByRole("status")).toContainText("Pencarian DOI tidak diaktifkan");
});

test("tempel kutipan APA dari Google Scholar: form terisi untuk diperiksa lalu disimpan", async ({ page }) => {
  await register(page);
  await page.goto("/references");
  await page.getByRole("button", { name: "Tambah referensi" }).click();
  const dlg = page.getByRole("dialog", { name: "Tambah referensi" });
  await dlg.getByLabel("Kutipan yang ditempel").fill("Kim, J., & Lee, S. (2002). Growth of tilapia under thermal stress. Journal of Aquaculture Science, 12(3), 45-67.");
  await dlg.getByRole("button", { name: "Isi otomatis" }).click();
  await expect(dlg.getByRole("status")).toContainText("Ditebak dari format APA");
  await expect(dlg.getByLabel("Judul")).toHaveValue("Growth of tilapia under thermal stress");
  await expect(dlg.getByLabel("Tahun")).toHaveValue("2002");
  await expect(dlg.getByLabel("Penulis")).toHaveValue(["Kim, J.", "Lee, S."].join(String.fromCharCode(10)));
  await expect(dlg.getByLabel("Nama jurnal")).toHaveValue("Journal of Aquaculture Science");
  await dlg.getByRole("button", { name: "Simpan & pilih" }).click();
  await expect(page.getByText("Growth of tilapia under thermal stress")).toBeVisible();
});

test("tempel beberapa BibTeX sekaligus: semuanya masuk ke pustaka", async ({ page }) => {
  await register(page);
  await page.goto("/references");
  await page.getByRole("button", { name: "Tambah referensi" }).click();
  const dlg = page.getByRole("dialog", { name: "Tambah referensi" });
  await dlg.getByLabel("Kutipan yang ditempel").fill(BIB);
  await expect(dlg.getByText("Terdeteksi: BibTeX")).toBeVisible();
  await dlg.getByRole("button", { name: "Isi otomatis" }).click();
  await expect(page.getByText("Statistika Dasar")).toBeVisible();
  await expect(page.getByText("Analisis DNA pada Tanaman", { exact: false })).toBeVisible();
});
