// Konversi dua arah antara JSON Tiptap (editor) dan document.schema.json (penyimpanan).
// Fungsi murni: tidak bergantung pada DOM atau instance editor, sehingga dapat diuji langsung.
//
// Prinsip:
// - Hanya node & mark yang ada di schema yang diteruskan; selebihnya dibuang (tempelan dari Word dsb.).
// - Node yang belum dapat diedit di M4 (persamaan, sitasi, referensi silang, catatan kaki) dibawa utuh
//   sebagai node atom read-only agar tidak hilang saat disimpan ulang.
// - Setiap block node wajib punya id; yang belum punya diberi id baru.

export type JSONNode = {
  type: string;
  attrs?: Record<string, unknown>;
  content?: JSONNode[];
  marks?: { type: string; attrs?: Record<string, unknown> }[];
  text?: string;
};

export type SchemaDoc = { type: "doc"; content: JSONNode[] };

export const ALLOWED_MARKS = new Set(["bold", "italic", "underline", "superscript", "subscript"]);

const ID_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";

export function newId(prefix = ""): string {
  const bytes = new Uint8Array(10);
  globalThis.crypto.getRandomValues(bytes);
  return prefix + Array.from(bytes, (b) => ID_ALPHABET[b % ID_ALPHABET.length]).join("");
}

// nama schema -> nama Tiptap
const TO_TIPTAP: Record<string, string> = {
  paragraph: "paragraph",
  heading: "heading",
  bullet_list: "bulletList",
  ordered_list: "orderedList",
  list_item: "listItem",
  blockquote: "blockquote",
  table: "table",
  table_row: "tableRow",
  figure: "figure",
  equation: "equationBlock",
  page_break: "pageBreak",
  hard_break: "hardBreak",
  citation: "citation",
  cross_ref: "crossRef",
  footnote: "footnote",
  text: "text",
};

const FROM_TIPTAP: Record<string, string> = Object.fromEntries(Object.entries(TO_TIPTAP).map(([k, v]) => [v, k]));
FROM_TIPTAP.tableCell = "table_cell";
FROM_TIPTAP.tableHeader = "table_cell";

// Block node yang wajib ber-id menurut schema (nama Tiptap).
export const BLOCK_ID_TYPES = ["paragraph", "heading", "bulletList", "orderedList", "blockquote", "table", "figure", "equationBlock", "pageBreak"];

function textMarks(marks: JSONNode["marks"]): JSONNode["marks"] | undefined {
  const kept = (marks ?? []).filter((m) => ALLOWED_MARKS.has(m.type)).map((m) => ({ type: m.type }));
  const unique = kept.filter((m, i) => kept.findIndex((k) => k.type === m.type) === i);
  return unique.length ? unique : undefined;
}

function withContent(node: JSONNode, content: JSONNode[] | undefined): JSONNode {
  return content && content.length ? { ...node, content } : node;
}

// --- schema -> Tiptap ----------------------------------------------------------------------------

export function toTiptap(doc: SchemaDoc): JSONNode {
  return { type: "doc", content: doc.content.map(nodeToTiptap) };
}

function nodeToTiptap(n: JSONNode): JSONNode {
  const a = n.attrs ?? {};
  switch (n.type) {
    case "text":
      return { type: "text", text: n.text, ...(n.marks ? { marks: n.marks } : {}) };
    case "table_cell":
      return withContent(
        { type: a.header ? "tableHeader" : "tableCell", attrs: { colspan: (a.colspan as number) ?? 1, rowspan: (a.rowspan as number) ?? 1 } },
        n.content?.map(nodeToTiptap),
      );
    case "footnote":
      // Isi catatan kaki disimpan sebagai atribut node atom (belum dapat diedit di M4).
      return { type: "footnote", attrs: { content: n.content ?? [] } };
    case "table_row":
    case "list_item":
      return withContent({ type: TO_TIPTAP[n.type] }, n.content?.map(nodeToTiptap));
    case "hard_break":
      return { type: "hardBreak" };
    case "table": {
      // Proporsi kolom (col_widths) → lebar piksel di editor agar garis kolom yang ditarik pengguna tetap terlihat.
      const { col_widths: weights, ...rest } = a as { col_widths?: number[] } & Record<string, unknown>;
      const rows = (n.content ?? []).map(nodeToTiptap);
      if (Array.isArray(weights) && weights.length) {
        const total = weights.reduce((x, y) => x + y, 0) || 1;
        const ratio = typeof a.width_ratio === "number" ? a.width_ratio : 1;
        const px = weights.map((w) => Math.max(40, Math.round((EDITOR_TABLE_PX * ratio * w) / total)));
        for (const row of rows) {
          let col = 0;
          for (const cell of row.content ?? []) {
            const span = Number(cell.attrs?.colspan) || 1;
            cell.attrs = { ...cell.attrs, colwidth: px.slice(col, col + span) };
            col += span;
          }
        }
      }
      return withContent({ type: "table", attrs: { ...rest } }, rows);
    }
    default: {
      const type = TO_TIPTAP[n.type];
      if (!type) throw new Error(`Node tidak dikenal: ${n.type}`);
      return withContent({ type, attrs: { ...a } }, n.content?.map(nodeToTiptap));
    }
  }
}

/** Lebar acuan tabel di editor (px) untuk mengubah proporsi kolom ↔ piksel. */
export const EDITOR_TABLE_PX = 620;

/** Proporsi kolom dari baris pertama (colwidth hasil tarik garis kolom); null bila belum semua kolom diatur. */
export function columnWidths(table: JSONNode): number[] | null {
  const first = table.content?.[0];
  const out: number[] = [];
  for (const cell of first?.content ?? []) {
    const span = Number(cell.attrs?.colspan) || 1;
    const cw = cell.attrs?.colwidth as (number | null)[] | null | undefined;
    for (let i = 0; i < span; i++) {
      const w = cw?.[i];
      if (typeof w !== "number" || w <= 0) return null;
      out.push(w);
    }
  }
  if (!out.length) return null;
  const total = out.reduce((x, y) => x + y, 0);
  return out.map((w) => Math.round((1000 * w) / total) / 1000);
}

// --- Tiptap -> schema ----------------------------------------------------------------------------

export function fromTiptap(doc: JSONNode): SchemaDoc {
  const seen = new Set<string>();
  return { type: "doc", content: (doc.content ?? []).flatMap((n) => nodeFromTiptap(n, seen)) };
}

function blockId(a: Record<string, unknown> | undefined, seen: Set<string>, prefix: string): string {
  let id = typeof a?.id === "string" && /^[A-Za-z0-9_-]{1,64}$/.test(a.id) ? a.id : "";
  if (!id || seen.has(id)) id = newId(prefix);
  seen.add(id);
  return id;
}

function inlineFromTiptap(nodes: JSONNode[] | undefined, seen: Set<string>): JSONNode[] | undefined {
  const out = (nodes ?? []).flatMap((n) => nodeFromTiptap(n, seen));
  return out.length ? out : undefined;
}

function nodeFromTiptap(n: JSONNode, seen: Set<string>): JSONNode[] {
  const a = n.attrs ?? {};
  switch (n.type) {
    case "text": {
      if (!n.text) return [];
      const marks = textMarks(n.marks);
      return [{ type: "text", text: n.text, ...(marks ? { marks } : {}) }];
    }
    case "hardBreak":
      return [{ type: "hard_break" }];
    case "paragraph":
      return [withContent({ type: "paragraph", attrs: { id: blockId(a, seen, "p") } }, inlineFromTiptap(n.content, seen))];
    case "heading": {
      const level = Math.min(Math.max(Number(a.level) || 1, 1), 3);
      return [withContent({ type: "heading", attrs: { id: blockId(a, seen, "h"), level } }, inlineFromTiptap(n.content, seen))];
    }
    case "bulletList":
    case "orderedList": {
      const items = (n.content ?? []).flatMap((c) => nodeFromTiptap(c, seen));
      if (!items.length) return [];
      return [{ type: FROM_TIPTAP[n.type], attrs: { id: blockId(a, seen, "l") }, content: items }];
    }
    case "listItem": {
      const content = (n.content ?? []).flatMap((c) => nodeFromTiptap(c, seen))
        .filter((c) => ["paragraph", "bullet_list", "ordered_list"].includes(c.type));
      return [{ type: "list_item", content: content.length ? content : [{ type: "paragraph", attrs: { id: newId("p") } }] }];
    }
    case "blockquote": {
      const paras = (n.content ?? []).flatMap((c) => nodeFromTiptap(c, seen)).filter((c) => c.type === "paragraph");
      if (!paras.length) return [];
      return [{ type: "blockquote", attrs: { id: blockId(a, seen, "q") }, content: paras }];
    }
    case "table": {
      const rows = (n.content ?? []).flatMap((c) => nodeFromTiptap(c, seen)).filter((r) => r.content?.length);
      if (!rows.length) return [];
      const tattrs: Record<string, unknown> = { id: blockId(a, seen, "t"), caption: String(a.caption ?? ""), note: (a.note as string) || null };
      if (a.numbered === false) tattrs.numbered = false;
      if (typeof a.width_ratio === "number" && a.width_ratio < 1) tattrs.width_ratio = Math.max(0.3, Math.round(a.width_ratio * 100) / 100);
      if (typeof a.border_style === "string" && a.border_style !== "three_line") tattrs.border_style = a.border_style;
      const widths = columnWidths(n);
      if (widths) tattrs.col_widths = widths;
      return [{ type: "table", attrs: tattrs, content: rows }];
    }
    case "tableRow": {
      const cells = (n.content ?? []).flatMap((c) => nodeFromTiptap(c, seen));
      return [{ type: "table_row", content: cells }];
    }
    case "tableCell":
    case "tableHeader": {
      const paras = (n.content ?? []).flatMap((c) => nodeFromTiptap(c, seen)).filter((c) => c.type === "paragraph");
      return [{
        type: "table_cell",
        attrs: { header: n.type === "tableHeader", colspan: Number(a.colspan) || 1, rowspan: 1 },
        content: paras.length ? paras : [{ type: "paragraph", attrs: { id: newId("p") } }],
      }];
    }
    case "figure": {
      const attrs: Record<string, unknown> = { id: blockId(a, seen, "f"), asset_id: a.asset_id, caption: String(a.caption ?? "") };
      if (typeof a.width_ratio === "number") attrs.width_ratio = a.width_ratio;
      return [{ type: "figure", attrs }];
    }
    case "equationBlock": {
      const attrs: Record<string, unknown> = { id: blockId(a, seen, "e"), latex_math: a.latex_math };
      if (typeof a.numbered === "boolean") attrs.numbered = a.numbered;
      return [{ type: "equation", attrs }];
    }
    case "pageBreak":
      return [{ type: "page_break", attrs: { id: blockId(a, seen, "b") } }];
    case "citation": {
      const attrs: Record<string, unknown> = { reference_ids: a.reference_ids };
      if (a.locator !== undefined) attrs.locator = a.locator;
      if (a.mode !== undefined) attrs.mode = a.mode;
      return [{ type: "citation", attrs }];
    }
    case "crossRef":
      return [{ type: "cross_ref", attrs: { target_id: a.target_id } }];
    case "footnote":
      return [{ type: "footnote", content: (a.content as JSONNode[]) ?? [] }];
    default:
      // Node yang tidak dikenal schema (mis. hasil tempel) dibuang; teksnya dipertahankan bila ada.
      return (n.content ?? []).flatMap((c) => nodeFromTiptap(c, seen));
  }
}

// --- bantuan validasi sisi klien ----------------------------------------------------------------

export function walk(nodes: JSONNode[] | undefined, fn: (n: JSONNode) => void): void {
  for (const n of nodes ?? []) {
    fn(n);
    walk(n.content, fn);
  }
}

/** Isi wajib yang belum ada (schema menolak): persamaan kosong. */
export function emptyEquations(doc: SchemaDoc): string[] {
  const out: string[] = [];
  walk(doc.content, (n) => {
    if (n.type === "equation" && !String(n.attrs?.latex_math ?? "").trim()) out.push(String(n.attrs?.id));
  });
  return out;
}

/** Judul tabel/gambar wajib diisi (schema). Mengembalikan daftar node yang belum lengkap. */
export function missingCaptions(doc: SchemaDoc): { id: string; type: "table" | "figure" }[] {
  const out: { id: string; type: "table" | "figure" }[] = [];
  walk(doc.content, (n) => {
    if ((n.type === "table" || n.type === "figure") && n.attrs?.numbered !== false && !String(n.attrs?.caption ?? "").trim()) {
      out.push({ id: String(n.attrs?.id), type: n.type });
    }
  });
  return out;
}

export function plainText(nodes: JSONNode[] | undefined): string {
  const parts: string[] = [];
  walk(nodes, (n) => {
    if (n.type === "text" && n.text) parts.push(n.text);
  });
  return parts.join(" ");
}
