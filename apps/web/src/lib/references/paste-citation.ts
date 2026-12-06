// Kutipan yang ditempel dari Google Scholar (BibTeX, APA, MLA, Chicago, Harvard, Vancouver) → data referensi.
// Tanpa AI: BibTeX & DOI akurat (diurai server / Crossref); format teks lain DITEBAK dengan pola dan selalu
// ditampilkan di form untuk diperiksa sebelum disimpan. Fungsi murni (diuji Vitest).
import type { Reference } from "../editor/citation-format";

export type Author = Reference["authors"][number];
export type Guess = { style: "APA" | "MLA" | "Chicago" | "Harvard" | "Vancouver" | "tidak dikenal"; reference: Partial<Reference>; missing: string[] };

export const isBibtex = (text: string) => /^\s*@\w+\s*[{(]/.test(text);

/** DOI di dalam teks/URL ("https://doi.org/10.1/x", "doi:10.1/x"), tanpa tanda baca penutup kalimat. */
export function extractDoi(text: string): string | null {
  const m = text.match(/\b10\.\d{4,9}\/[^\s"<>]+/);
  return m ? m[0].replace(/[.,;:)\]]+$/, "") : null;
}

const INITIALS = /^(?:[A-Z][a-z]?\.\s?-?\s?)+$/; // "J.", "J. K.", "J.-P."
const VANCOUVER_INITIALS = /^[A-Z]{1,4}$/;

const clean = (s: string) => s.replace(/\s+/g, " ").trim();
const stripEnd = (s: string) => clean(s).replace(/[.,;:\s]+$/, "");

/** Daftar penulis dalam berbagai gaya → [{family, given}] (organisasi bila tidak bisa dipisah). */
export function parseAuthors(raw: string, style: Guess["style"]): Author[] {
  const s = clean(raw.replace(/\bet al\.?/gi, "").replace(/\.\.\./g, ",")).replace(/[,\s]+$/, "");
  if (!s) return [];
  const tokens = s.split(/\s*,\s*(?:&\s*|and\s+)?|\s+(?:&|and|dan)\s+/).map((t) => t.trim()).filter(Boolean);
  const out: Author[] = [];
  for (let i = 0; i < tokens.length; i++) {
    const t = tokens[i];
    const next = tokens[i + 1];
    if (style === "Vancouver") {
      const parts = t.split(" ");
      const last = parts.at(-1)!;
      out.push(parts.length > 1 && VANCOUVER_INITIALS.test(last) ? { family: parts.slice(0, -1).join(" "), given: last.split("").join(". ") + "." } : { family: t });
      continue;
    }
    const pairsWithNext = next !== undefined && !t.includes(" ") && (INITIALS.test(next) || ((style === "MLA" || style === "Chicago") && i === 0));
    if (pairsWithNext || (next !== undefined && INITIALS.test(next))) {
      out.push({ family: t, given: next });
      i++;
    } else if (t.includes(" ") && (style === "MLA" || style === "Chicago")) {
      const parts = t.split(" "); // penulis ke-2 dst. di MLA/Chicago: "Nama Keluarga"
      out.push({ family: parts.at(-1)!, given: parts.slice(0, -1).join(" ") });
    } else {
      out.push({ family: t });
    }
  }
  return out;
}

function pages(s: string): string | undefined {
  const m = s.match(/(?:pp?\.\s*)?(\d+)\s*[-–—]\s*(\d+)/);
  return m ? `${m[1]}-${m[2]}` : undefined;
}

/** "Journal of X, 12(3), 45-67." / "Journal of X 12.3 (2002): 45-67." / "Journal, vol. 12, no. 3, 2002, pp. 45-67." */
function container(rest: string): Pick<Reference, "container_title" | "volume" | "issue" | "pages"> {
  const r = rest.replace(/https?:\/\/\S+/g, "").replace(/\bdoi:\s*\S+/gi, "");
  const name = r.match(/^\s*([^,\d(]*[^,\d(\s])/);
  const vol = r.match(/vol\.\s*(\d+)/i) ?? r.match(/(?:^|[,\s])(\d+)\s*(?:\(|\.\d|,|\s*no\.)/);
  const issue = r.match(/no\.\s*(\w+)/i) ?? r.match(/\b\d+\.(\d+)\b/) ?? r.match(/\d+\((\w+)\)/);
  return {
    container_title: name ? stripEnd(name[1]) || null : null,
    volume: vol ? vol[1] : null,
    issue: issue ? issue[1] : null,
    pages: pages(r) ?? null,
  };
}

const firstSentence = (s: string) => {
  const m = s.match(/^(.+?[.?!])(?:\s|$)/);
  return m ? [stripEnd(m[1]), s.slice(m[0].length)] : [stripEnd(s), ""];
};

/** Tebak isi kutipan teks. Hasilnya untuk mengisi form — pengguna tetap memeriksa sebelum menyimpan. */
export function guessCitation(text: string): Guess {
  const t = clean(text);
  const doi = extractDoi(t);
  let style: Guess["style"] = "tidak dikenal";
  let ref: Partial<Reference> = {};
  let m: RegExpMatchArray | null;

  if ((m = t.match(/^(.+?)\s*\((\d{4})[a-z]?\)\.\s*(.+)$/))) {
    // APA: Kim, J., & Lee, S. (2002). Judul. Jurnal, 12(3), 45-67.
    style = "APA";
    const [title, rest] = firstSentence(m[3]);
    ref = { authors: parseAuthors(m[1], style), year: Number(m[2]), title, ...container(rest) };
  } else if ((m = t.match(/^(.+?)\.\s*["“](.+?)[.,]?["”]\s*(.*)$/))) {
    // MLA / Chicago: Kim, Jae, and Sung Lee. "Judul." Jurnal 12.3 (2002): 45-67.
    style = /\bno\.\s*\d/.test(m[3]) && !/\bvol\./i.test(m[3]) ? "Chicago" : "MLA";
    const year = m[3].match(/\((\d{4})\)/) ?? m[3].match(/\b(1[5-9]\d\d|20\d\d)\b/);
    ref = { authors: parseAuthors(m[1], style), title: stripEnd(m[2]), year: year ? Number(year[1]) : undefined, ...container(m[3]) };
  } else if ((m = t.match(/^(.+?)\.\s*(.+?)\.\s*(.+?)\.\s*(\d{4})[^;]*;\s*(\d+)(?:\((\w+)\))?:\s*(\d+\s*[-–]\s*\d+)/))) {
    // Vancouver: Kim J, Lee S. Judul. Jurnal. 2002;12(3):45-67.
    style = "Vancouver";
    ref = { authors: parseAuthors(m[1], style), title: stripEnd(m[2]), container_title: stripEnd(m[3]), year: Number(m[4]), volume: m[5], issue: m[6] ?? null, pages: pages(m[7]) ?? null };
  } else if ((m = t.match(/^(.+?),\s*(\d{4})[a-z]?\.\s*(.+)$/))) {
    // Harvard: Kim, J. and Lee, S., 2002. Judul. Jurnal, 12(3), pp.45-67.
    style = "Harvard";
    const [title, rest] = firstSentence(m[3]);
    ref = { authors: parseAuthors(m[1], style), year: Number(m[2]), title, ...container(rest) };
  } else {
    const year = t.match(/\b(1[5-9]\d\d|20\d\d)\b/);
    ref = { title: t.slice(0, 300), year: year ? Number(year[1]) : undefined };
  }

  ref.type = ref.container_title && (ref.volume || ref.pages) ? "article" : ref.container_title ? "article" : "book";
  if (ref.type === "book" && ref.container_title) ref.publisher = ref.container_title;
  if (doi) ref.doi = doi;
  const missing = [
    !ref.authors?.length && "penulis",
    !ref.year && "tahun",
    !ref.title && "judul",
    ref.type === "article" && !ref.container_title && "nama jurnal",
  ].filter(Boolean) as string[];
  return { style, reference: ref, missing };
}
