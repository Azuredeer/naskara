import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { fromTiptap, missingCaptions, toTiptap, type JSONNode, type SchemaDoc } from "./convert";

const fixture = JSON.parse(readFileSync(path.resolve(__dirname, "../../../../../fixtures/dummy/document-fmipa.json"), "utf-8"));

// Bentuk kanonik: nilai default schema ditulis eksplisit agar perbandingan adil.
function canonical(n: JSONNode): JSONNode {
  const out: JSONNode = { ...n };
  if (n.type === "table") out.attrs = { note: null, ...n.attrs };
  if (n.type === "table_cell") out.attrs = { header: false, colspan: 1, rowspan: 1, ...n.attrs };
  if (n.content) out.content = n.content.map(canonical);
  return out;
}

describe("konversi schema <-> Tiptap", () => {
  it("bolak-balik fixture FMIPA tanpa kehilangan data (semua jenis node)", () => {
    for (const section of fixture.sections) {
      const original = canonical(section.content) as SchemaDoc;
      const back = fromTiptap(toTiptap(section.content));
      expect(back).toEqual(original);
    }
  });

  it("idempoten", () => {
    const once = fromTiptap(toTiptap(fixture.sections[4].content));
    expect(fromTiptap(toTiptap(once))).toEqual(once);
  });

  it("nama node Tiptap sesuai ekstensi editor", () => {
    const t = toTiptap({ type: "doc", content: [
      { type: "bullet_list", attrs: { id: "l1" }, content: [{ type: "list_item", content: [{ type: "paragraph", attrs: { id: "p1" } }] }] },
      { type: "page_break", attrs: { id: "b1" } },
    ] });
    expect(t.content?.map((n) => n.type)).toEqual(["bulletList", "pageBreak"]);
    expect(t.content?.[0].content?.[0].type).toBe("listItem");
  });

  it("membuang node & mark yang tidak dikenal schema", () => {
    const back = fromTiptap({ type: "doc", content: [
      { type: "paragraph", attrs: { id: "p1" }, content: [
        { type: "text", text: "tebal", marks: [{ type: "bold" }, { type: "link", attrs: { href: "x" } }, { type: "strike" }] },
      ] },
      { type: "codeBlock", content: [{ type: "text", text: "kode" }] },
      { type: "horizontalRule" },
    ] });
    expect(back.content[0].content?.[0].marks).toEqual([{ type: "bold" }]);
    expect(JSON.stringify(back)).not.toContain("codeBlock");
    expect(JSON.stringify(back)).not.toContain("horizontalRule");
  });

  it("memberi id pada block tanpa id dan mengganti id duplikat", () => {
    const back = fromTiptap({ type: "doc", content: [
      { type: "paragraph", attrs: { id: "sama" } },
      { type: "paragraph", attrs: { id: "sama" } },
      { type: "heading", attrs: { level: 1 } },
    ] });
    const ids = back.content.map((n) => n.attrs?.id as string);
    expect(ids[0]).toBe("sama");
    expect(new Set(ids).size).toBe(3);
    expect(ids.every((id) => /^[A-Za-z0-9_-]{1,64}$/.test(id))).toBe(true);
  });

  it("tableHeader menjadi table_cell header dan rowspan dipaksa 1", () => {
    const back = fromTiptap({ type: "doc", content: [{ type: "table", attrs: { id: "t1", caption: "Uji" }, content: [
      { type: "tableRow", content: [{ type: "tableHeader", attrs: { colspan: 2, rowspan: 3 }, content: [{ type: "paragraph", attrs: { id: "c1" } }] }] },
    ] }] });
    expect(back.content[0].content?.[0].content?.[0].attrs).toEqual({ header: true, colspan: 2, rowspan: 1 });
  });

  it("tabel tanpa nomor: atribut dibawa dan judul kosong diizinkan", () => {
    const doc = fromTiptap({ type: "doc", content: [{ type: "table", attrs: { id: "t1", caption: "", numbered: false }, content: [
      { type: "tableRow", content: [{ type: "tableCell", attrs: { colspan: 1 }, content: [{ type: "paragraph", attrs: { id: "p1" } }] }] },
    ] }] });
    expect(doc.content[0].attrs).toEqual({ id: "t1", caption: "", note: null, numbered: false });
    expect(missingCaptions(doc)).toEqual([]);
  });

  it("mendeteksi judul tabel/gambar kosong", () => {
    const doc: SchemaDoc = { type: "doc", content: [
      { type: "figure", attrs: { id: "f1", asset_id: "a", caption: " " } },
      { type: "table", attrs: { id: "t1", caption: "Ada" }, content: [] },
    ] };
    expect(missingCaptions(doc)).toEqual([{ id: "f1", type: "figure" }]);
  });
});

describe("lebar tabel & kolom", () => {
  it("bolak-balik: width_ratio & col_widths dipertahankan", () => {
    const cell = (t: string) => ({ type: "table_cell", attrs: { header: false, colspan: 1, rowspan: 1 }, content: [{ type: "paragraph", attrs: { id: `p${t}` }, content: [{ type: "text", text: t }] }] });
    const doc = { type: "doc" as const, content: [{ type: "table", attrs: { id: "t1", caption: "Uji", note: null, width_ratio: 0.75, col_widths: [0.2, 0.6, 0.2] }, content: [{ type: "table_row", content: [cell("a"), cell("b"), cell("c")] }] }] };
    const tt = toTiptap(doc);
    expect(tt.content?.[0].content?.[0].content?.[1].attrs?.colwidth).toEqual([279]);   // 620 x 0.75 x 0.6
    const back = fromTiptap(tt);
    expect(back.content[0].attrs).toMatchObject({ width_ratio: 0.75, col_widths: [0.2, 0.6, 0.2] });
  });
  it("kolom belum diatur → tanpa col_widths; lebar penuh tidak disimpan", () => {
    const tt = { type: "doc", content: [{ type: "table", attrs: { id: "t2", caption: "X", width_ratio: 1 }, content: [{ type: "tableRow", content: [{ type: "tableCell", attrs: { colspan: 1 }, content: [{ type: "paragraph", attrs: { id: "q" } }] }] }] }] };
    const back = fromTiptap(tt as never);
    expect(back.content[0].attrs).not.toHaveProperty("col_widths");
    expect(back.content[0].attrs).not.toHaveProperty("width_ratio");
  });
});
