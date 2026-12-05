import { expect, test, type Page } from "@playwright/test";
import { apiAs } from "./publish-helper";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";
const RUN = Date.now().toString(36);
const MIPA_PROGRAM = `Statistika Uji ${RUN}`;          // di FMIPA USK (cakupan admin@e2e)
const OTHER_PROGRAM = `Hukum Uji ${RUN}`;             // di kampus lain

test.describe.configure({ mode: "serial" });

test.beforeAll(async () => {
  // Data seed hanya berisi FMIPA tanpa prodi; buat prodi uji + kampus lain lewat API super admin.
  const root = await apiAs("root@e2e.example.ac.id");
  const org = await (await root.get("/api/v1/org")).json();
  const fmipa = org.faculties.find((f: { code: string }) => f.code === "FMIPA");
  const code = `S${RUN}`.slice(0, 20).toUpperCase();
  expect((await root.post("/api/v1/admin/study-programs", { data: { faculty_id: fmipa.id, code, name: MIPA_PROGRAM, degree_level: "S1" } })).ok()).toBeTruthy();
  const uni = await (await root.post("/api/v1/admin/universities", { data: { code: `K${RUN}`.slice(0, 20).toUpperCase(), name: `Kampus Lain ${RUN}` } })).json();
  const fac = await (await root.post("/api/v1/admin/faculties", { data: { university_id: uni.id, code: "FH", name: "Fakultas Hukum" } })).json();
  expect((await root.post("/api/v1/admin/study-programs", { data: { faculty_id: fac.id, code: "HK", name: OTHER_PROGRAM, degree_level: "S1" } })).ok()).toBeTruthy();
  await root.dispose();
});

async function register(page: Page, email: string, program?: string) {
  await page.context().clearCookies();
  await page.goto("/register");
  await page.getByRole("textbox", { name: "Nama lengkap" }).fill(`Mhs ${email.split("@")[0]}`);
  await page.getByRole("textbox", { name: "Email" }).fill(email);
  await page.getByLabel("Password").filter({ visible: true }).fill(PASSWORD);
  if (program) {
    await page.getByRole("searchbox", { name: "Cari program studi" }).fill(program.split(" ").slice(0, 2).join(" "));
    await page.getByRole("list", { name: "Hasil pencarian program studi" }).getByRole("button", { name: new RegExp(program) }).click();
    await expect(page.getByText(program)).toBeVisible();
  }
  await page.getByRole("button", { name: "Daftar" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

async function sendFeedback(page: Page, message: string) {
  await page.getByRole("button", { name: "Umpan balik" }).click();
  const dlg = page.getByRole("dialog", { name: "Kirim umpan balik" });
  await dlg.getByLabel("Ceritakan").fill(message);
  await dlg.getByRole("button", { name: "Kirim" }).click();
  await expect(dlg.getByText("Terima kasih")).toBeVisible();
  await dlg.getByRole("button", { name: "Selesai" }).click();
}

test("daftar dengan memilih prodi lewat pencarian; tanpa prodi → pengingat → isi di Akun", async ({ page }) => {
  await register(page, `mipa-${RUN}@e2e.example.ac.id`, MIPA_PROGRAM);
  await expect(page.getByRole("note")).toHaveCount(0);
  await sendFeedback(page, `Masukan dari FMIPA ${RUN}`);

  await register(page, `lain-${RUN}@kampus-lain.ac.id`);
  await expect(page.getByRole("note")).toContainText("Program studi Anda belum diisi");
  await page.getByRole("note").getByRole("link", { name: "Lengkapi di halaman Akun" }).click();
  await expect(page).toHaveURL(/\/account/);
  await page.getByRole("searchbox", { name: "Cari program studi" }).fill("Hukum Uji");
  await page.getByRole("button", { name: new RegExp(OTHER_PROGRAM) }).click();
  await page.getByRole("button", { name: "Simpan" }).click();
  await expect(page.getByRole("status")).toContainText("Data diri tersimpan");
  await page.goto("/dashboard");
  await expect(page.getByRole("note")).toHaveCount(0);
  await sendFeedback(page, `Masukan dari kampus lain ${RUN}`);
});

test("admin fakultas hanya melihat data fakultasnya; super admin bisa memilih cakupan", async ({ page }) => {
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Email" }).fill("admin@e2e.example.ac.id");
  await page.getByLabel("Password").filter({ visible: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/dashboard/);

  await page.goto("/admin/guidelines");
  await page.getByRole("navigation").getByRole("link", { name: "Umpan balik" }).click();
  // cakupan bawaan = fakultasnya (prodi uji di bawahnya juga tersedia di pemilih)
  await expect(page.getByLabel("Cakupan data").locator("option:checked")).toContainText("Fakultas Matematika");
  await expect(page.getByText(`Masukan dari FMIPA ${RUN}`)).toBeVisible();
  await expect(page.getByText(`Masukan dari kampus lain ${RUN}`)).toHaveCount(0);

  await page.getByRole("navigation").getByRole("link", { name: "Dasbor pilot" }).click();
  await expect(page.getByRole("heading", { name: "Dasbor pilot" })).toBeVisible();
  await expect(page.getByText(/Fakultas Matematika.*diperbarui/)).toBeVisible();

  // super admin: pilih kampus lain di pemilih cakupan
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Email" }).fill("root@e2e.example.ac.id");
  await page.getByLabel("Password").filter({ visible: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Masuk" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/admin/feedback");
  await page.getByRole("tab", { name: "Semua" }).click();
  await expect(page.getByText(`Masukan dari kampus lain ${RUN}`)).toBeVisible();
  const scopeSelect = page.getByLabel("Cakupan data");
  const value = await scopeSelect.locator("option", { hasText: `Kampus Lain ${RUN}` }).getAttribute("value");
  await scopeSelect.selectOption(value!);
  await expect(page.getByText(`Masukan dari kampus lain ${RUN}`)).toBeVisible();
  await expect(page.getByText(`Masukan dari FMIPA ${RUN}`)).toHaveCount(0);
});
