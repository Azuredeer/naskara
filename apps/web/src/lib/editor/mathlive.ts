// Jembatan antara kolom persamaan visual (MathLive) dan LaTeX yang disimpan.
// LaTeX yang disimpan tetap harus lolos allowlist renderer (packages/core/uskcore/mathguard.py), jadi perintah khusus
// MathLive diterjemahkan ke perintah standar di sini, bukan dengan melonggarkan allowlist.

const SIMPLE: [RegExp, string][] = [
  [/\\mleft\b/g, "\\left"],
  [/\\mright\b/g, "\\right"],
  [/\\differentialD\b/g, "d"],
  [/\\exponentialE\b/g, "e"],
  [/\\imaginaryI\b/g, "i"],
  [/\\le\b(?!ft)/g, "\\leq"],
  [/\\ge\b/g, "\\geq"],
  [/\\ne\b/g, "\\neq"],
  [/\\lt\b/g, "<"],
  [/\\gt\b/g, ">"],
  [/\\lbrack\b/g, "["],
  [/\\rbrack\b/g, "]"],
  [/\\lbrace\b/g, "\\{"],
  [/\\rbrace\b/g, "\\}"],
  [/\\[lr]?vert\b/g, "|"],
  [/\\doubleprime\b/g, "''"],
  [/\\colon\b/g, ":"],
  [/\\mathstrut\b/g, ""],
  [/\\displaystyle\b/g, ""],
];

/** Kotak isian yang belum diisi. */
const PLACEHOLDER = /\\placeholder(\[[^\]]*\])?\{[^{}]*\}/g;

export function hasEmptyBox(latex: string): boolean {
  return /\\placeholder\b/.test(latex);
}

/** LaTeX dari MathLive → LaTeX standar yang diterima renderer. Kotak kosong dibiarkan agar bisa ditandai. */
export function normalizeMathLive(latex: string): string {
  let out = latex;
  for (const [re, to] of SIMPLE) out = out.replace(re, to);
  // \operatorname{sen} → \mathrm{sen}
  out = out.replace(/\\operatorname\*?\{/g, "\\mathrm{");
  return out.replace(/\s{2,}/g, " ").trim();
}

/** Hapus kotak kosong (mis. sebelum validasi atau saat pengguna memilih tetap menyimpan). */
export function stripEmptyBoxes(latex: string): string {
  return latex.replace(PLACEHOLDER, "").replace(/\{\s*\}/g, "{}");
}

/**
 * Potongan palet ("|" = posisi kursor, "{}" = isian kosong) → perintah sisip MathLive:
 * setiap isian menjadi kotak yang bisa diisi langsung (#?), kursor ke kotak pertama.
 */
export function paletteToMathLive(snippet: string): string {
  return snippet.replace("|", "#?").replace(/\{\}/g, "{#?}").replace(/\[\]/g, "[#?]").trim();
}
