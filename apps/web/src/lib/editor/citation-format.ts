// Pratinjau sitasi APA di editor. PDF tetap memakai biblatex-apa; ini hanya tampilan agar penulis tahu
// referensi mana yang dikutip. Kata sambung & "et al." mengikuti aturan template (citation.*).

export type Reference = {
  id: string;
  type: string;
  title: string;
  authors: { family?: string; given?: string; organization?: string }[];
  year: number;
  container_title?: string | null;
  publisher?: string | null;
  volume?: string | null;
  issue?: string | null;
  pages?: string | null;
  doi?: string | null;
  url?: string | null;
  accessed_on?: string | null;
};

export type CitationStyle = { conjunction: string; etAl: string; locatorPrefix: string };

export function citationStyle(rules: Record<string, { value: unknown }> | undefined): CitationStyle {
  const lang = rules?.["citation.language"]?.value ?? rules?.["document.language"]?.value;
  const conj = rules?.["citation.parenthetical_conjunction"]?.value;
  const english = lang === "english";
  return {
    conjunction: conj === "and" ? (english ? "and" : "dan") : "&",
    etAl: english ? "et al." : "dkk.",
    locatorPrefix: english ? "p." : "hlm.",
  };
}

function names(ref: Reference, style: CitationStyle): string {
  const fam = ref.authors.map((a) => a.organization || a.family || "?");
  if (fam.length === 1) return fam[0];
  if (fam.length === 2) return `${fam[0]} ${style.conjunction} ${fam[1]}`;
  return `${fam[0]} ${style.etAl}`;
}

export function formatCitation(
  refs: (Reference | undefined)[],
  mode: "parenthetical" | "narrative" | undefined,
  locator: string | null | undefined,
  style: CitationStyle,
): string {
  const known = refs.filter((r): r is Reference => !!r);
  if (!known.length) return "[referensi tidak ditemukan]";
  const loc = locator ? `, ${locator}` : "";
  if (mode === "narrative") {
    return known.map((r) => `${names(r, style)} (${r.year}${loc})`).join("; ");
  }
  return `(${known.map((r) => `${names(r, style)}, ${r.year}`).join("; ")}${loc})`;
}

/** Ringkas untuk daftar pustaka di dialog: "Kim, J., & Lee, S. (2002). Judul." */
export function formatReferenceLine(ref: Reference): string {
  const authors = ref.authors
    .map((a) => a.organization || [a.family, a.given ? `${a.given.trim().charAt(0)}.` : ""].filter(Boolean).join(", "))
    .join(", ");
  const tail = [ref.container_title, ref.volume && `${ref.volume}${ref.issue ? `(${ref.issue})` : ""}`, ref.pages]
    .filter(Boolean)
    .join(", ");
  return `${authors} (${ref.year}). ${ref.title}.${tail ? ` ${tail}.` : ""}`;
}
