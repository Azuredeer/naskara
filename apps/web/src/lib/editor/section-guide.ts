// Panduan bagian dokumen untuk mahasiswa: pengelompokan (Halaman awal / Isi / Bagian akhir), penjelasan sederhana
// tiap halaman, dan kelengkapan data. Fungsi murni (diuji Vitest).
import type { StructureItem } from "../types";

/** Judul yang dipakai sebuah bagian. Bab selalu boleh diganti mahasiswa (judul template menjadi judul bawaan);
 *  bagian lain yang dikunci template memakai judul template. Sama dengan renderer PDF (uskrender). */
export function sectionTitle(item: { title?: string | null; title_locked?: unknown; render_as?: string }, sec: { title?: string | null }): string {
  if (item.title_locked && item.render_as !== "chapter") return item.title ?? "";
  return sec.title || item.title || "";
}

export type Group = { id: "front" | "body" | "back"; label: string; items: StructureItem[] };

const isChapter = (s: StructureItem) => s.render_as === "chapter";

/** Bagian sebelum bab pertama = halaman awal; bab = isi; sesudah bab terakhir = bagian akhir. */
export function groupStructure(structure: StructureItem[]): Group[] {
  const first = structure.findIndex(isChapter);
  const last = structure.length - 1 - [...structure].reverse().findIndex(isChapter);
  if (first < 0) return [{ id: "body", label: "Isi dokumen", items: structure }];
  return [
    { id: "front" as const, label: "Halaman awal", items: structure.slice(0, first) },
    { id: "body" as const, label: "Isi (bab)", items: structure.slice(first, last + 1) },
    { id: "back" as const, label: "Bagian akhir", items: structure.slice(last + 1) },
  ].filter((g) => g.items.length);
}

type Rules = Record<string, { value: unknown } | undefined>;
const num = (rules: Rules, key: string) => (typeof rules[key]?.value === "number" ? (rules[key]!.value as number) : null);

export type Guide = { label: string; what: string; tips: string[] };

/** Nama ramah & penjelasan singkat sebuah bagian (template boleh memberi judul apa pun). */
export function guideFor(item: StructureItem, rules: Rules = {}): Guide {
  const title = (item.title as string | null | undefined) ?? (item.toc_title as string | null | undefined) ?? item.key;
  const src = item.source;
  if (item.kind === "generated") {
    switch (src) {
      case "cover":
        return { label: "Sampul", what: "Dibuat otomatis dari Data dokumen (judul, nama, NPM, prodi, tahun) dan logo kampus.", tips: ["Anda tidak perlu mengetik halaman ini; cukup lengkapi Data dokumen."] };
      case "title_page":
        return { label: "Halaman judul", what: "Dibuat otomatis dari Data dokumen: judul, jenis dokumen, nama & NPM, logo, nama prodi/fakultas/universitas, bulan & tahun.", tips: ["Anda tidak perlu mengetik halaman ini; cukup lengkapi Data dokumen."] };
      case "approval_page":
        return { label: "Halaman pengesahan", what: "Dibuat otomatis: judul, identitas Anda, nama & NIP pembimbing serta pimpinan, dan tanggal lulus/pengesahan.", tips: ["Isi nama dan NIP pembimbing, dekan, dan koordinator prodi di Data dokumen.", "Tanda tangan dibubuhkan pada versi cetak."] };
      case "statement":
        return { label: title && title !== item.key ? toSentence(title) : "Pernyataan", what: "Pernyataan keaslian/bebas plagiasi yang dibuat otomatis dengan identitas Anda.", tips: ["Isi tempat & tanggal lahir serta tanggal pernyataan di Data dokumen."] };
      case "toc":
        return { label: "Daftar isi", what: "Dibuat otomatis dari judul bab dan subjudul yang Anda tulis. Nomor halaman diisi saat PDF dibuat.", tips: ["Untuk mengubah daftar isi, ubah judul bab/subjudul di bagiannya masing-masing."] };
      case "list_of_tables":
        return { label: "Daftar tabel", what: "Dibuat otomatis dari judul tabel yang Anda sisipkan.", tips: [] };
      case "list_of_figures":
        return { label: "Daftar gambar", what: "Dibuat otomatis dari judul gambar yang Anda sisipkan.", tips: [] };
      case "list_of_appendices":
        return { label: "Daftar lampiran", what: "Dibuat otomatis dari judul lampiran.", tips: [] };
      case "bibliography":
        return { label: "Daftar pustaka", what: "Dibuat otomatis dari referensi yang Anda kutip di teks, sesuai gaya sitasi template.", tips: ["Tambah sitasi lewat tombol Sitasi di editor; kelola referensi di Pustaka referensi."] };
    }
  }
  switch (item.render_as) {
    case "abstract": {
      const words = num(rules, "abstract.max_words");
      const kmin = num(rules, "abstract.keywords_min");
      const kmax = num(rules, "abstract.keywords_max");
      const english = item.key.endsWith("_en");
      return {
        label: english ? "Abstrak (Inggris)" : "Abstrak",
        what: english ? "Terjemahan abstrak dalam bahasa Inggris." : "Ringkasan penelitian: tujuan, metode, hasil utama, dan kesimpulan.",
        tips: [
          ...(words ? [`Maksimal ${words} kata, satu paragraf.`] : []),
          kmin && kmax ? `Kata kunci ${kmin}–${kmax} kata, diisi di Data dokumen.` : "Kata kunci diisi di Data dokumen.",
        ],
      };
    }
    case "chapter": {
      const heads = (item.default_headings as string[] | undefined) ?? [];
      return { label: toSentence(title), what: heads.length ? "Subjudul wajib sudah disiapkan; isi teks di bawah masing-masing subjudul." : "Tulis isi bab ini; tambahkan subjudul lewat pilihan Jenis paragraf.", tips: heads.length ? [`Subjudul: ${heads.join(", ")}.`] : [] };
    }
    case "appendix":
      return { label: "Lampiran", what: "Data pendukung (tabel mentah, kuesioner, kode program, dll.). Beri judul setiap lampiran.", tips: ["Tambahkan lampiran lain lewat “+ Tambah” di daftar bagian."] };
    default:
      return { label: toSentence(title), what: unnumberedWhat(item.key, title), tips: [] };
  }
}

function unnumberedWhat(key: string, title: string): string {
  const t = `${key} ${title}`.toLowerCase();
  if (t.includes("pengantar") || t.includes("foreword")) return "Ucapan syukur dan terima kasih kepada pihak yang membantu, ditutup tempat, tanggal, dan nama Anda.";
  if (t.includes("deklarasi") || t.includes("declaration")) return "Pernyataan bahwa penelitian merupakan bagian dari penelitian dosen/kelompok (bila berlaku), sesuai format di pedoman.";
  if (t.includes("persembahan")) return "Halaman persembahan (opsional).";
  if (t.includes("istilah") || t.includes("glossary")) return "Daftar istilah/singkatan beserta artinya.";
  if (t.includes("biodata") || t.includes("riwayat")) return "Riwayat hidup singkat: identitas dan riwayat pendidikan.";
  return "Tulis isi bagian ini sesuai pedoman.";
}

const SMALL_WORDS = new Set(["dan", "di", "ke", "dari", "yang", "untuk", "atau", "pada", "dengan", "terhadap", "and", "of", "the", "in", "on", "for"]);

/** "HASIL DAN PEMBAHASAN" → "Hasil dan Pembahasan"; judul yang sudah campuran huruf dibiarkan. */
export function toSentence(s: string): string {
  if (s !== s.toUpperCase()) return s;
  return s
    .toLowerCase()
    .split(/(\s+)/)
    .map((w, i) => (i > 0 && SMALL_WORDS.has(w) ? w : w.charAt(0).toUpperCase() + w.slice(1)))
    .join("");
}

/** Nilai metadata berdasarkan path ("supervisors.0.name"); dianggap kosong bila null/""/[]. */
export function metaFilled(metadata: Record<string, unknown>, path: string): boolean {
  let cur: unknown = metadata;
  for (const part of path.split(".")) {
    if (cur == null) return false;
    cur = Array.isArray(cur) ? cur[Number(part)] : (cur as Record<string, unknown>)[part];
  }
  return !(cur == null || cur === "" || (Array.isArray(cur) && cur.length === 0));
}

export type OutlineEntry = { level: 0 | 1 | 2 | 3; number: string; text: string; sectionId: string; nodeId?: string };

const ROMAN: [number, string][] = [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"], [90, "XC"], [50, "L"], [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
export function roman(n: number): string {
  let out = "";
  for (const [v, s] of ROMAN) while (n >= v) { out += s; n -= v; }
  return out;
}

type OutlineSection = { id: string; section_key: string; title?: string | null; content: { content?: OutlineNode[] } };
type OutlineNode = { type: string; attrs?: Record<string, unknown>; content?: OutlineNode[]; text?: string };

const textOf = (nodes: OutlineNode[] | undefined): string =>
  (nodes ?? []).map((n) => (n.type === "text" ? (n.text ?? "") : textOf(n.content))).join("");

const NOT_IN_TOC = new Set(["cover", "title_page", "toc"]);

/** Daftar isi yang hidup: urutan bagian, bab, dan subjudul beserta nomornya, dihitung dari konten saat ini
 *  (sama dengan aturan penomoran template: label bab, gaya nomor bab, kedalaman penomoran). */
export function buildOutline(structure: StructureItem[], sections: OutlineSection[], rules: Rules = {}): OutlineEntry[] {
  const style = rules["heading.chapter.number_style"]?.value;
  const prefix = (rules["heading.chapter.label_prefix"]?.value as string | undefined) ?? "BAB";
  const depth = num(rules, "heading.numbering_depth") ?? 3;
  const out: OutlineEntry[] = [];
  let chapter = 0;
  let appendix = 0;
  for (const item of structure) {
    if (item.kind === "generated") {
      if (!NOT_IN_TOC.has(item.source ?? "")) out.push({ level: 0, number: "", text: guideFor(item).label.toUpperCase(), sectionId: `generated:${item.key}` });
      continue;
    }
    for (const sec of sections.filter((s) => s.section_key === item.key)) {
      const title = sectionTitle(item, sec);
      if (item.render_as === "chapter") {
        chapter += 1;
        const n = style === "arabic" ? String(chapter) : roman(chapter);
        out.push({ level: 0, number: `${prefix} ${n}`.trim(), text: title.toUpperCase(), sectionId: sec.id });
        const counters = [0, 0, 0];
        for (const node of sec.content.content ?? []) {
          if (node.type !== "heading") continue;
          const level = Math.min(Math.max(Number(node.attrs?.level ?? 1), 1), 3) as 1 | 2 | 3;
          counters[level - 1] += 1;
          for (let i = level; i < 3; i++) counters[i] = 0;
          const number = level + 1 <= depth ? [chapter, ...counters.slice(0, level)].join(".") : "";
          out.push({ level, number, text: textOf(node.content), sectionId: sec.id, nodeId: node.attrs?.id as string | undefined });
        }
      } else if (item.render_as === "appendix") {
        appendix += 1;
        out.push({ level: 1, number: `Lampiran ${appendix}`, text: title, sectionId: sec.id });
      } else {
        out.push({ level: 0, number: "", text: title.toUpperCase(), sectionId: sec.id });
      }
    }
  }
  return out;
}
