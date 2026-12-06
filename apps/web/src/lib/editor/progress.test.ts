import { describe, expect, it } from "vitest";
import type { StructureItem } from "../types";
import { documentProgress } from "./progress";

// Sama persis dengan packages/core/tests/test_progress.py agar hasil server & web identik.
const TPL = [
  { key: "title_page", kind: "generated", requires_metadata: ["title", "author", "supervisors.0.name"] },
  { key: "abstract", kind: "editable", required: true, requires_metadata: ["keywords_id"] },
  { key: "chapter_1", kind: "editable", required: true },
  { key: "chapter_2", kind: "editable", required: true },
  { key: "appendix", kind: "editable", repeatable: true },
] as StructureItem[];
const H = { type: "heading", content: [{ type: "text", text: "Latar Belakang" }] };
const P = { type: "paragraph", content: [{ type: "text", text: "Isi." }] };
const EMPTY = { type: "paragraph" };
const sec = (key: string, ...content: object[]) => ({ section_key: key, content: { content: content as never } });

describe("documentProgress", () => {
  it("menghitung tulisan (bukan subjudul bawaan) dan data", () => {
    const p = documentProgress(TPL, [sec("abstract", P), sec("chapter_1", H, EMPTY)], { title: "X", author: "Y", supervisors: [], keywords_id: [] });
    expect(p).toEqual({ sections_written: 1, sections_total: 3, data_filled: 2, data_total: 4, percent: Math.round((100 * 3) / 7) });
  });
  it("dokumen lengkap = 100", () => {
    const p = documentProgress(TPL, [sec("abstract", P), sec("chapter_1", H, P), sec("chapter_2", P)], { title: "X", author: "Y", supervisors: [{ name: "Z" }], keywords_id: ["a"] });
    expect(p.percent).toBe(100);
  });
});
