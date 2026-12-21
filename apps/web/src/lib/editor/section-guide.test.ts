import { describe, expect, it } from "vitest";
import type { StructureItem } from "../types";
import { buildOutline, groupStructure, guideFor, metaFilled, roman, sectionTitle, toSentence } from "./section-guide";

const S = (key: string, extra: Partial<StructureItem>): StructureItem => ({ key, kind: "editable", ...extra }) as StructureItem;
const structure: StructureItem[] = [
  S("title_page", { kind: "generated", source: "title_page" }),
  S("abstract_id", { render_as: "abstract", title: "ABSTRAK", title_locked: true }),
  S("toc", { kind: "generated", source: "toc" }),
  S("chapter_1", { render_as: "chapter", title: "PENDAHULUAN", title_locked: true, default_headings: ["Latar Belakang"] }),
  S("chapter_2", { render_as: "chapter", title: "TINJAUAN KEPUSTAKAAN", title_locked: true }),
  S("bibliography", { kind: "generated", source: "bibliography" }),
  S("appendix", { render_as: "appendix", repeatable: true }),
];
const rules = { "heading.chapter.number_style": { value: "roman_upper" }, "heading.chapter.label_prefix": { value: "BAB" }, "heading.numbering_depth": { value: 3 }, "abstract.max_words": { value: 250 }, "abstract.keywords_min": { value: 4 }, "abstract.keywords_max": { value: 6 } };
const h = (id: string, level: number, text: string) => ({ type: "heading", attrs: { id, level }, content: [{ type: "text", text }] });

describe("section-guide", () => {
  it("mengelompokkan halaman awal, bab, dan bagian akhir", () => {
    expect(groupStructure(structure).map((g) => [g.id, g.items.map((i) => i.key)])).toEqual([
      ["front", ["title_page", "abstract_id", "toc"]],
      ["body", ["chapter_1", "chapter_2"]],
      ["back", ["bibliography", "appendix"]],
    ]);
  });

  it("memberi nama ramah & panduan dari aturan template", () => {
    expect(guideFor(structure[0]).label).toBe("Halaman judul");
    const ab = guideFor(structure[1], rules);
    expect(ab.tips).toEqual(["Maksimal 250 kata, satu paragraf.", "Kata kunci 4–6 kata, diisi di Data dokumen."]);
    expect(guideFor(structure[3]).label).toBe("Pendahuluan");
    expect(toSentence("Bab campuran")).toBe("Bab campuran");
    expect(toSentence("HASIL DAN PEMBAHASAN")).toBe("Hasil dan Pembahasan");
  });

  it("memeriksa kelengkapan data bertingkat", () => {
    const m = { title: "X", supervisors: [{ name: "" }], keywords_id: [] };
    expect(metaFilled(m, "title")).toBe(true);
    expect(metaFilled(m, "supervisors.0.name")).toBe(false);
    expect(metaFilled(m, "supervisors.1.name")).toBe(false);
    expect(metaFilled(m, "keywords_id")).toBe(false);
  });

  it("menyusun daftar isi hidup dengan nomor bab & subjudul", () => {
    const sections = [
      { id: "a", section_key: "abstract_id", title: "ABSTRAK", content: { content: [] } },
      { id: "c1", section_key: "chapter_1", title: "PENDAHULUAN", content: { content: [h("h1", 1, "Latar Belakang"), h("h2", 2, "Masalah"), h("h3", 1, "Tujuan")] } },
      { id: "c2", section_key: "chapter_2", title: "TINJAUAN KEPUSTAKAAN", content: { content: [h("h4", 1, "Teori")] } },
      { id: "l1", section_key: "appendix", title: "Data mentah", content: { content: [] } },
    ];
    const toc = buildOutline(structure, sections, rules).map((e) => `${e.level}|${e.number}|${e.text}`);
    expect(toc).toEqual([
      "0||ABSTRAK", "0|BAB I|PENDAHULUAN", "1|1.1|Latar Belakang", "2|1.1.1|Masalah", "1|1.2|Tujuan",
      "0|BAB II|TINJAUAN KEPUSTAKAAN", "1|2.1|Teori", "0||DAFTAR PUSTAKA", "1|Lampiran 1|Data mentah",
    ]);
    expect(roman(14)).toBe("XIV");
  });
});

import { previewStyle, toMm } from "./preview-style";

describe("preview-style", () => {
  it("membaca margin, huruf, spasi, dan judul bab dari aturan template", () => {
    const s = previewStyle({
      "page.paper_size": { value: "A4" },
      "page.margin_left": { value: { amount: 3.5, unit: "cm" } },
      "page.margin_top": { value: { amount: 3, unit: "cm" } },
      "typography.font_family": { value: "TeX Gyre Termes" },
      "typography.font_size": { value: { amount: 12, unit: "pt" } },
      "typography.line_spacing": { value: 1.5 },
      "paragraph.first_line_indent": { value: { amount: 1.25, unit: "cm" } },
      "heading.chapter.font_size": { value: { amount: 14, unit: "pt" } },
      "spacing.chapter_title_after": { value: 4.5 },
    });
    expect([s.pageWidthMm, s.pageHeightMm, s.margin.left, s.margin.top]).toEqual([210, 297, 35, 30]);
    expect(s.fontFamily).toContain("Times New Roman");
    expect([s.fontPt, s.lineSpacing, s.indentMm, s.chapter.fontPt, s.chapter.afterLines]).toEqual([12, 1.5, 12.5, 14, 4.5]);
    expect(toMm({ amount: 1, unit: "in" }, 0)).toBeCloseTo(25.4);
  });
});

describe("sectionTitle", () => {
  it("bab selalu boleh diganti mahasiswa; judul template jadi bawaan", () => {
    const bab = { render_as: "chapter", title: "PENDAHULUAN", title_locked: true };
    expect(sectionTitle(bab, { title: "LATAR BELAKANG PENELITIAN" })).toBe("LATAR BELAKANG PENELITIAN");
    expect(sectionTitle(bab, { title: null })).toBe("PENDAHULUAN");
    expect(sectionTitle(bab, { title: "" })).toBe("PENDAHULUAN");
  });
  it("bagian lain yang dikunci tetap memakai judul template", () => {
    expect(sectionTitle({ render_as: "abstract", title: "ABSTRAK", title_locked: true }, { title: "RINGKASAN" })).toBe("ABSTRAK");
    expect(sectionTitle({ render_as: "appendix", title: null }, { title: "Data Mentah" })).toBe("Data Mentah");
  });
  it("judul bab yang diganti dipakai di daftar isi", () => {
    const out = buildOutline(structure, [{ id: "c1", section_key: "chapter_1", title: "Latar Belakang", content: { content: [] } }], {});
    expect(out.find((e) => e.sectionId === "c1")?.text).toBe("LATAR BELAKANG");
  });
});
