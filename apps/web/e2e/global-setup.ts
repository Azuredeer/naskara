import { execFileSync } from "node:child_process";
import { rmSync } from "node:fs";
import path from "node:path";

export default function globalSetup() {
  rmSync(process.env.E2E_MAIL_DIR!, { recursive: true, force: true });
  execFileSync(process.env.E2E_PYTHON_RESOLVED!, ["scripts/e2e_seed.py"], {
    cwd: path.resolve(__dirname, "../../api"),
    env: { ...process.env, DATABASE_URL: process.env.E2E_DATABASE_URL, PYTHONIOENCODING: "utf-8" },
    stdio: "inherit",
  });
}
