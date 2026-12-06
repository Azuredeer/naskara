import { defineConfig, devices } from "@playwright/test";
import path from "node:path";

// File spec diberi awalan nomor: urutan penting (01-admin menguji keadaan awal seed sebelum template diterbitkan).
// E2E memerlukan PostgreSQL dengan database khusus e2e (skemanya dibuat ulang setiap run):
//   E2E_DATABASE_URL=postgresql+psycopg://usk:usk@localhost:5432/usk_e2e npm run e2e
// Web harus sudah di-build dengan API_ORIGIN=http://localhost:8000 (default).
const DB = process.env.E2E_DATABASE_URL ?? "postgresql+psycopg://usk:usk@localhost:5432/usk_e2e";
const apiDir = path.resolve(__dirname, "../api");
const python = process.env.E2E_PYTHON ?? path.join(apiDir, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");

// Email reset password ditulis sebagai .eml (MAIL_BACKEND=file) agar e2e dapat membaca tautannya.
const MAIL_DIR = path.resolve(__dirname, "test-results", "e2e-mail");

process.env.E2E_DATABASE_URL = DB;
process.env.E2E_MAIL_DIR = MAIL_DIR;
process.env.E2E_PYTHON_RESOLVED = python;

export default defineConfig({
  testDir: "./e2e",
  globalSetup: "./e2e/global-setup.ts",
  fullyParallel: false,
  workers: 1,
  timeout: 180_000,
  expect: { timeout: 15_000 },
  reporter: [["list"]],
  use: { baseURL: "http://localhost:3000", trace: "retain-on-failure", ...devices["Desktop Chrome"] },
  webServer: [
    {
      command: `"${python}" -m uvicorn app.main:app --port 8000 --timeout-keep-alive 65`,
      cwd: apiDir,
      url: "http://localhost:8000/api/health",
      env: { DATABASE_URL: DB, COOKIE_SECURE: "false", ALLOWED_ORIGINS: "http://localhost:3000", ENVIRONMENT: "development", RENDER_MODE: "background", STORAGE_BACKEND: "local", STORAGE_LOCAL_DIR: "var/storage-e2e", REGISTER_MAX_PER_IP_PER_HOUR: "0", MAIL_BACKEND: "file", MAIL_FILE_DIR: MAIL_DIR, CROSSREF_ENABLED: "false" },
      reuseExistingServer: false,
      timeout: 180_000,
    },
    {
      command: "npx next start -p 3000",
      url: "http://localhost:3000/login",
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
