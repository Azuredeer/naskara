import { execFileSync } from "node:child_process";
import path from "node:path";

export default function globalSetup() {
  execFileSync(process.env.E2E_PYTHON_RESOLVED!, ["scripts/e2e_seed.py"], {
    cwd: path.resolve(__dirname, "../../api"),
    env: { ...process.env, DATABASE_URL: process.env.E2E_DATABASE_URL, PYTHONIOENCODING: "utf-8" },
    stdio: "inherit",
  });
}
