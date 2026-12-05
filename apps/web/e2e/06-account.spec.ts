import { expect, test, type Page } from "@playwright/test";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";

const PASSWORD = process.env.E2E_PASSWORD ?? "e2e-rahasia-123";
const MAIL_DIR = process.env.E2E_MAIL_DIR!;

test.describe.configure({ mode: "serial" });

/** Tautan reset terbaru untuk alamat tertentu dari .eml (MAIL_BACKEND=file). */
async function resetLink(to: string): Promise<string> {
  let link: string | undefined;
  await expect.poll(() => {
    let files: string[] = [];
    try {
      files = readdirSync(MAIL_DIR).filter((f) => f.endsWith(".eml")).sort();
    } catch {
      return undefined;
    }
    for (const f of files.reverse()) {
      // quoted-printable: sambungan baris lunak "=\n" dan "=3D" dikembalikan
      const raw = readFileSync(path.join(MAIL_DIR, f), "utf8").replace(/=\r?\n/g, "").replace(/=3D/g, "=");
      if (!raw.includes(`To: ${to}`)) continue;
      link = raw.match(/https?:\/\/\S+\/reset-password#token=[\w-]+/)?.[0];
      return link;
    }
    return undefined;
  }, { timeout: 15_000 }).toBeTruthy();
  return link!;
}

async function login(page: Page, email: string, password: string) {
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Email" }).fill(email);
  await page.getByLabel("Password").filter({ visible: true }).fill(password);
  await page.getByRole("button", { name: "Masuk" }).click();
}

async function registerUser(page: Page, email: string) {
  await page.context().clearCookies();
  await page.goto("/register");
  await page.getByRole("textbox", { name: "Nama lengkap" }).fill("Pengguna Akun");
  await page.getByRole("textbox", { name: "Email" }).fill(email);
  await page.getByLabel("Password").filter({ visible: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Daftar" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
}

test("lupa password: tautan dari email → password baru → masuk", async ({ page }) => {
  const email = `lupa-${Date.now()}@e2e.example.ac.id`;
  await registerUser(page, email);

  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByRole("link", { name: "Lupa password?" }).click();
  await page.getByRole("textbox", { name: "Email" }).fill(email);
  await page.getByRole("button", { name: "Kirim tautan reset" }).click();
  await expect(page.getByRole("status")).toContainText("Bila email tersebut terdaftar");

  const link = await resetLink(email);
  await page.goto(link);
  await expect(page).toHaveURL(/\/reset-password$/); // token dihapus dari address bar
  await page.getByLabel(/^Password baru/).filter({ visible: true }).fill("password-baru-e2e-1");
  await page.getByLabel("Ulangi password baru").filter({ visible: true }).fill("password-lain-e2e-1");
  await page.getByRole("button", { name: "Simpan password baru" }).click();
  await expect(page.locator("p[role=alert]")).toContainText("tidak sama");
  await page.getByLabel("Ulangi password baru").filter({ visible: true }).fill("password-baru-e2e-1");
  await page.getByRole("button", { name: "Simpan password baru" }).click();
  await expect(page.getByRole("status")).toContainText("Password berhasil diganti");

  // tautan yang sama tidak dapat dipakai lagi
  await page.goto(link);
  await page.getByLabel(/^Password baru/).filter({ visible: true }).fill("password-ketiga-e2e");
  await page.getByLabel("Ulangi password baru").filter({ visible: true }).fill("password-ketiga-e2e");
  await page.getByRole("button", { name: "Simpan password baru" }).click();
  await expect(page.locator("p[role=alert]")).toContainText("tidak berlaku");

  await login(page, email, PASSWORD);
  await expect(page.getByText("Email atau password salah.")).toBeVisible();
  await login(page, email, "password-baru-e2e-1");
  await expect(page).toHaveURL(/\/dashboard/);
});

test("reset oleh admin: password sementara → wajib ganti → lanjut bekerja", async ({ page }) => {
  const email = `direset-${Date.now()}@e2e.example.ac.id`;
  await registerUser(page, email);

  await login(page, "root@e2e.example.ac.id", PASSWORD);
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto("/admin/users");
  await page.getByPlaceholder("Cari nama atau email").fill(email);
  await page.getByRole("button", { name: "Cari" }).click();
  const row = page.getByRole("row").filter({ hasText: email });
  page.once("dialog", (d) => d.accept());
  await row.getByRole("button", { name: "Reset password" }).click();
  const dlg = page.getByRole("dialog", { name: "Password sementara" });
  const temp = (await dlg.getByLabel("Password sementara").textContent())!.trim();
  expect(temp).toMatch(/^[a-z2-9]{4}(-[a-z2-9]{4}){3}$/);
  await dlg.getByRole("button", { name: "Selesai" }).click();
  await expect(row.getByText("Menunggu ganti password")).toBeVisible();

  await login(page, email, temp);
  await expect(page).toHaveURL(/\/change-password/);
  await expect(page.locator("p[role=alert]")).toContainText("Admin telah mereset password Anda");
  // halaman lain dialihkan kembali sampai password diganti
  await page.goto("/dashboard");
  await expect(page).toHaveURL(/\/change-password/);

  await page.getByLabel("Password sementara").filter({ visible: true }).fill(temp);
  await page.getByLabel(/^Password baru/).filter({ visible: true }).fill("password-pilihan-sendiri");
  await page.getByLabel("Ulangi password baru").filter({ visible: true }).fill("password-pilihan-sendiri");
  await page.getByRole("button", { name: "Ganti password" }).click();
  await expect(page.getByRole("status")).toContainText("Password berhasil diganti");
  await page.getByRole("link", { name: "Lanjut ke Dashboard" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByRole("button", { name: "Dokumen baru" })).toBeVisible();
});
