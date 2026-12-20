// Gaya pratinjau langsung dari aturan template (fungsi murni, diuji Vitest). Pratinjau = perkiraan tampilan halaman
// (ukuran kertas, margin, huruf, spasi, indentasi, judul bab); hasil akhir yang persis tetap dari PDF.
type Rules = Record<string, { value: unknown } | undefined>;
type Length = { amount: number; unit: string };

const PAPER_MM: Record<string, [number, number]> = { A4: [210, 297], F4: [215, 330], Letter: [215.9, 279.4], A5: [148, 210] };

export function toMm(v: unknown, fallback: number): number {
  const l = v as Length | undefined;
  if (!l || typeof l.amount !== "number") return fallback;
  switch (l.unit) {
    case "cm": return l.amount * 10;
    case "mm": return l.amount;
    case "in": return l.amount * 25.4;
    case "pt": return (l.amount * 25.4) / 72.27;
    default: return fallback;
  }
}

export function toPt(v: unknown, fallback: number): number {
  const l = v as Length | undefined;
  if (!l || typeof l.amount !== "number") return fallback;
  return l.unit === "pt" ? l.amount : (toMm(l, 0) * 72.27) / 25.4;
}

const n = (rules: Rules, k: string, fallback: number) => (typeof rules[k]?.value === "number" ? (rules[k]!.value as number) : fallback);

export type PreviewStyle = {
  pageWidthMm: number;
  pageHeightMm: number;
  margin: { top: number; right: number; bottom: number; left: number };
  fontFamily: string;
  fontPt: number;
  /** tinggi satu baris spasi tunggal (pt); spasi aturan "N baris" = N × nilai ini */
  linePt: number;
  lineSpacing: number;
  align: "justify" | "left";
  indentMm: number;
  indentAfterHeading: boolean;
  spaceAfterPt: number;
  chapter: { align: "center" | "left"; fontPt: number; uppercase: boolean; prefix: string; numberStyle: string; afterLines: number };
  section: { fontPt: number; uppercase: boolean; beforeLines: number; afterLines: number };
  subsection: { beforeLines: number; afterLines: number };
  quoteSpacing: number;
  equation: { left: boolean; indentMm: number };
};

export function previewStyle(rules: Rules): PreviewStyle {
  const paper = PAPER_MM[String(rules["page.paper_size"]?.value ?? "A4")] ?? PAPER_MM.A4;
  const landscape = rules["page.orientation"]?.value === "landscape";
  const fontPt = toPt(rules["typography.font_size"]?.value, 12);
  const family = String(rules["typography.font_family"]?.value ?? "Times New Roman");
  return {
    pageWidthMm: landscape ? paper[1] : paper[0],
    pageHeightMm: landscape ? paper[0] : paper[1],
    margin: {
      top: toMm(rules["page.margin_top"]?.value, 30),
      right: toMm(rules["page.margin_right"]?.value, 30),
      bottom: toMm(rules["page.margin_bottom"]?.value, 30),
      left: toMm(rules["page.margin_left"]?.value, 40),
    },
    // TeX Gyre Termes = klon Times; peramban tanpa font itu memakai Times New Roman.
    fontFamily: `"${family}", ${/termes|times/i.test(family) ? '"Times New Roman", Times, ' : ""}serif`,
    fontPt,
    linePt: fontPt * 1.2,
    lineSpacing: n(rules, "typography.line_spacing", 1.5),
    align: rules["paragraph.alignment"]?.value === "left" ? "left" : "justify",
    indentMm: toMm(rules["paragraph.first_line_indent"]?.value, 12.5),
    indentAfterHeading: rules["paragraph.indent_after_heading"]?.value !== false,
    spaceAfterPt: toPt(rules["paragraph.space_after"]?.value, 0),
    chapter: {
      align: rules["heading.chapter.alignment"]?.value === "left" ? "left" : "center",
      fontPt: toPt(rules["heading.chapter.font_size"]?.value, fontPt + 2),
      uppercase: rules["heading.chapter.uppercase"]?.value !== false,
      prefix: String(rules["heading.chapter.label_prefix"]?.value ?? "BAB"),
      numberStyle: String(rules["heading.chapter.number_style"]?.value ?? "roman_upper"),
      afterLines: n(rules, "spacing.chapter_title_after", 2),
    },
    section: {
      fontPt: toPt(rules["heading.section.font_size"]?.value, fontPt),
      uppercase: rules["heading.section.uppercase"]?.value === true,
      beforeLines: n(rules, "spacing.section_before", 1.5),
      afterLines: n(rules, "spacing.section_after", 1),
    },
    subsection: { beforeLines: n(rules, "spacing.subsection_before", 1.5), afterLines: n(rules, "spacing.subsection_after", 1) },
    quoteSpacing: n(rules, "spacing.quote", 1),
    equation: { left: rules["equation.alignment"]?.value === "left", indentMm: toMm(rules["equation.indent"]?.value, 0) },
  };
}

/** px per mm pada 96 dpi (satuan CSS). */
export const PX_PER_MM = 96 / 25.4;
