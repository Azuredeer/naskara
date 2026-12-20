// Palet persamaan: simbol & rumus siap pakai agar pengguna tidak harus hafal LaTeX. Semua potongan hanya memakai
// perintah yang diizinkan renderer (packages/core/uskcore/mathguard.py) — diuji di math-palette.test.ts.
// Tanda "|" = posisi kursor setelah disisipkan (dihapus saat disisipkan).

export type PaletteItem = { label: string; snippet: string; preview?: string };
export type PaletteGroup = { id: string; title: string; items: PaletteItem[] };

export const MATH_PALETTE: PaletteGroup[] = [
  {
    id: "struktur",
    title: "Struktur",
    items: [
      { label: "Pecahan", snippet: "\\frac{|}{}", preview: "\\frac{a}{b}" },
      { label: "Akar kuadrat", snippet: "\\sqrt{|}", preview: "\\sqrt{x}" },
      { label: "Akar pangkat n", snippet: "\\sqrt[|]{}", preview: "\\sqrt[n]{x}" },
      { label: "Pangkat", snippet: "^{|}", preview: "x^{2}" },
      { label: "Indeks bawah", snippet: "_{|}", preview: "x_{i}" },
      { label: "Jumlah (sigma)", snippet: "\\sum_{i=1}^{n} |", preview: "\\sum_{i=1}^{n}" },
      { label: "Hasil kali", snippet: "\\prod_{i=1}^{n} |", preview: "\\prod_{i=1}^{n}" },
      { label: "Integral", snippet: "\\int_{|}^{} \\, dx", preview: "\\int_{a}^{b}" },
      { label: "Limit", snippet: "\\lim_{x \\to |} ", preview: "\\lim_{x \\to \\infty}" },
      { label: "Kurung otomatis", snippet: "\\left( | \\right)", preview: "\\left( x \\right)" },
      { label: "Nilai mutlak", snippet: "\\left| | \\right|", preview: "\\left| x \\right|" },
      { label: "Rata-rata (garis atas)", snippet: "\\bar{|}", preview: "\\bar{x}" },
      { label: "Topi (taksiran)", snippet: "\\hat{|}", preview: "\\hat{\\beta}" },
      { label: "Vektor", snippet: "\\vec{|}", preview: "\\vec{v}" },
      { label: "Kombinasi", snippet: "\\binom{|}{}", preview: "\\binom{n}{k}" },
      { label: "Teks biasa", snippet: "\\text{|}", preview: "\\text{teks}" },
    ],
  },
  {
    id: "yunani",
    title: "Huruf Yunani",
    items: ["alpha", "beta", "gamma", "delta", "varepsilon", "theta", "lambda", "mu", "pi", "rho", "sigma", "tau", "phi", "chi", "omega",
      "Gamma", "Delta", "Theta", "Lambda", "Sigma", "Phi", "Omega"].map((n) => ({ label: n, snippet: `\\${n} ` , preview: `\\${n}` })),
  },
  {
    id: "operator",
    title: "Operator & relasi",
    items: [
      ["plus-minus", "pm"], ["kali", "times"], ["bagi", "div"], ["titik kali", "cdot"], ["kurang dari sama dengan", "leq"],
      ["lebih dari sama dengan", "geq"], ["tidak sama dengan", "neq"], ["kira-kira", "approx"], ["identik", "equiv"], ["sebanding", "propto"],
      ["menuju", "rightarrow"], ["maka", "Rightarrow"], ["jika dan hanya jika", "Leftrightarrow"], ["tak hingga", "infty"], ["turunan parsial", "partial"],
      ["nabla", "nabla"], ["anggota", "in"], ["bukan anggota", "notin"], ["himpunan bagian", "subseteq"], ["gabungan", "cup"],
      ["irisan", "cap"], ["untuk semua", "forall"], ["ada", "exists"], ["derajat", "circ"], ["titik-titik", "ldots"],
    ].map(([label, cmd]) => ({ label, snippet: `\\${cmd} `, preview: `\\${cmd}` })),
  },
  {
    id: "rumus",
    title: "Rumus siap pakai",
    items: [
      { label: "Rata-rata", snippet: "\\bar{x} = \\frac{1}{n} \\sum_{i=1}^{n} x_i" },
      { label: "Simpangan baku sampel", snippet: "s = \\sqrt{\\frac{\\sum_{i=1}^{n} (x_i - \\bar{x})^2}{n - 1}}" },
      { label: "Varians", snippet: "s^2 = \\frac{1}{n - 1} \\sum_{i=1}^{n} (x_i - \\bar{x})^2" },
      { label: "Regresi linear", snippet: "y = \\beta_0 + \\beta_1 x + \\varepsilon" },
      { label: "Korelasi Pearson", snippet: "r = \\frac{\\sum (x_i - \\bar{x})(y_i - \\bar{y})}{\\sqrt{\\sum (x_i - \\bar{x})^2 \\sum (y_i - \\bar{y})^2}}" },
      { label: "Rumus abc", snippet: "x_{1,2} = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}" },
      { label: "Persen galat", snippet: "\\text{galat} = \\left| \\frac{x - x_0}{x_0} \\right| \\times 100" },
      { label: "Pythagoras", snippet: "c = \\sqrt{a^2 + b^2}" },
      { label: "Hukum Newton II", snippet: "F = m \\cdot a" },
      { label: "Konsentrasi molar", snippet: "M = \\frac{n}{V}" },
      { label: "Laju reaksi (turunan)", snippet: "v = -\\frac{d[A]}{dt}" },
      { label: "Peluang", snippet: "P(A) = \\frac{n(A)}{n(S)}" },
    ],
  },
  {
    // Rumus dengan kotak kosong: pengguna mengisi angka hasil pengamatannya sendiri (Tab pindah ke kotak berikutnya).
    id: "isian",
    title: "Isi nilai",
    items: [
      { label: "Hitung rata-rata", snippet: "\\bar{x} = \\frac{| + {} + {}}{{}} = {}", preview: "\\bar{x} = \\frac{70 + 80 + 90}{3} = 80" },
      { label: "Persentase", snippet: "P = \\frac{|}{{}} \\times 100 = {}", preview: "P = \\frac{18}{24} \\times 100 = 75" },
      { label: "Rumus abc dengan angka", snippet: "x_{1,2} = \\frac{-(|) \\pm \\sqrt{({})^2 - 4({})({})}}{2({})}", preview: "x_{1,2} = \\frac{-(5) \\pm \\sqrt{(5)^2 - 4(1)(6)}}{2(1)}" },
      { label: "Pythagoras dengan angka", snippet: "c = \\sqrt{|^2 + {}^2} = {}", preview: "c = \\sqrt{3^2 + 4^2} = 5" },
      { label: "Newton II dengan angka", snippet: "F = | \\cdot {} = {} \\text{ N}", preview: "F = 2 \\cdot 9{,}8 = 19{,}6 \\text{ N}" },
      { label: "Molaritas dengan angka", snippet: "M = \\frac{|}{{}} = {} \\text{ M}", preview: "M = \\frac{0{,}5}{0{,}25} = 2 \\text{ M}" },
      { label: "Galat relatif", snippet: "\\text{galat} = \\left| \\frac{| - {}}{{}} \\right| \\times 100 = {}", preview: "\\text{galat} = \\left| \\frac{9{,}6 - 9{,}8}{9{,}8} \\right| \\times 100 = 2{,}04" },
    ],
  },
];

/** Sisipkan potongan di posisi kursor; kembalikan teks baru & posisi kursor (di tanda "|" atau setelah potongan). */
export function insertSnippet(value: string, start: number, end: number, snippet: string): { text: string; caret: number } {
  const marker = snippet.indexOf("|");
  const clean = snippet.replace("|", "");
  const before = value.slice(0, start);
  const sep = before && !/[\s{(^_]$/.test(before) && clean.startsWith("\\") ? " " : "";
  const text = before + sep + clean + value.slice(end);
  const caret = before.length + sep.length + (marker >= 0 ? marker : clean.length);
  return { text, caret };
}
