import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { insertSnippet, MATH_PALETTE } from "./math-palette";

// Ambil daftar perintah yang diizinkan langsung dari renderer agar palet tidak pernah menawarkan perintah terlarang.
const guard = readFileSync(path.resolve(__dirname, "../../../../../packages/core/uskcore/mathguard.py"), "utf-8");
const block = guard.slice(guard.indexOf("ALLOWED_COMMANDS"), guard.indexOf(".split()"));
const allowed = new Set((block.match(/"""([\s\S]*?)"""/g) ?? []).flatMap((s) => s.replace(/"""/g, "").split(/\s+/)).filter(Boolean));

describe("palet persamaan", () => {
  it("hanya memakai perintah yang diizinkan renderer", () => {
    expect(allowed.has("frac") && allowed.has("alpha")).toBe(true);
    for (const g of MATH_PALETTE) for (const it of g.items) {
      for (const [, cmd] of `${it.snippet} ${it.preview ?? ""}`.matchAll(/\\([A-Za-z]+)/g)) {
        expect(allowed.has(cmd), `${it.label}: ${cmd}`).toBe(true);
      }
      // perintah satu simbol (mis. \, \%) hanya yang ada di ALLOWED_SYMBOL_COMMANDS renderer
      for (const [, sym] of `${it.snippet} ${it.preview ?? ""}`.matchAll(/\\([^A-Za-z])/g)) {
        expect([",", ";", "!", ":", "{", "}", "|", " "].includes(sym), `${it.label}: simbol ${sym}`).toBe(true);
      }
    }
  });
  it("menyisipkan di posisi kursor dan menaruh kursor di tempat isian", () => {
    expect(insertSnippet("x = ", 4, 4, "\\frac{|}{}")).toEqual({ text: "x = \\frac{}{}", caret: 10 });
    expect(insertSnippet("a", 1, 1, "\\pm ")).toEqual({ text: "a \\pm ", caret: 6 });
  });
});
