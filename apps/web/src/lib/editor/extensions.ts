// Ekstensi Tiptap yang dibatasi pada node & mark document.schema.json.
import { Extension, Node, mergeAttributes, type AnyExtension } from "@tiptap/core";
import { Subscript } from "@tiptap/extension-subscript";
import { Superscript } from "@tiptap/extension-superscript";
import { Table, TableCell, TableHeader, TableRow } from "@tiptap/extension-table";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";
import { ReactNodeViewRenderer, type ReactNodeViewProps } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import type { ComponentType } from "react";
import { BLOCK_ID_TYPES, newId } from "./convert";

/** Atribut `id` untuk semua block node + plugin yang mengisi id kosong/duplikat (mis. setelah Enter memecah paragraf). */
export const BlockId = Extension.create({
  name: "blockId",
  addGlobalAttributes() {
    return [
      {
        types: BLOCK_ID_TYPES,
        attributes: {
          id: {
            default: null,
            keepOnSplit: false,
            parseHTML: (el) => el.getAttribute("data-id"),
            renderHTML: (attrs) => (attrs.id ? { "data-id": attrs.id } : {}),
          },
        },
      },
    ];
  },
  addProseMirrorPlugins() {
    const types = new Set(BLOCK_ID_TYPES);
    return [
      new Plugin({
        key: new PluginKey("blockId"),
        appendTransaction: (transactions, _old, state) => {
          if (!transactions.some((t) => t.docChanged)) return null;
          const seen = new Set<string>();
          const tr = state.tr;
          let changed = false;
          state.doc.descendants((node, pos) => {
            if (!types.has(node.type.name)) return true;
            const id = node.attrs.id as string | null;
            if (!id || seen.has(id)) {
              const fresh = newId(node.type.name[0]);
              tr.setNodeMarkup(pos, undefined, { ...node.attrs, id: fresh });
              seen.add(fresh);
              changed = true;
            } else {
              seen.add(id);
            }
            return true;
          });
          return changed ? tr.setMeta("addToHistory", false) : null;
        },
      }),
    ];
  },
});

/** Tabel dengan judul (wajib) dan catatan sumber; sel hanya berisi paragraf (schema). */
const CaptionedTable = Table.extend({
  addAttributes() {
    return {
      ...this.parent?.(),
      caption: { default: "", parseHTML: (el) => el.getAttribute("data-caption") ?? "", renderHTML: (a) => ({ "data-caption": a.caption }) },
      note: { default: null, parseHTML: (el) => el.getAttribute("data-note"), renderHTML: (a) => (a.note ? { "data-note": a.note } : {}) },
    };
  },
  addProseMirrorPlugins() {
    return [
      ...(this.parent?.() ?? []),
      new Plugin({
        key: new PluginKey("tableCaption"),
        props: {
          // Judul ditampilkan di atas tabel sebagai widget (diubah lewat panel properti tabel).
          decorations: (state) => {
            const decos: Decoration[] = [];
            state.doc.descendants((node, pos) => {
              if (node.type.name !== "table") return true;
              const caption = String(node.attrs.caption ?? "").trim();
              decos.push(
                Decoration.widget(pos, () => {
                  const el = document.createElement("div");
                  el.className = caption ? "table-caption" : "table-caption table-caption-missing";
                  el.textContent = caption ? `Tabel: ${caption}` : "Tabel belum berjudul — klik tabel lalu isi judul di panel";
                  el.contentEditable = "false";
                  return el;
                }, { side: -1, key: `cap-${node.attrs.id}-${caption}` }),
              );
              return false;
            });
            return DecorationSet.create(state.doc, decos);
          },
        },
      }),
    ];
  },
});

const ParagraphCell = TableCell.extend({ content: "paragraph+" });
const ParagraphHeader = TableHeader.extend({ content: "paragraph+" });

export const PageBreak = Node.create({
  name: "pageBreak",
  group: "block",
  atom: true,
  selectable: true,
  addAttributes: () => ({ id: { default: null } }),
  parseHTML: () => [{ tag: "div[data-page-break]" }],
  renderHTML: ({ HTMLAttributes }) => ["div", mergeAttributes(HTMLAttributes, { "data-page-break": "", class: "page-break" }), "Halaman baru"],
});

/** Persamaan (M6): dibawa utuh, ditampilkan read-only. */
export const EquationBlock = Node.create({
  name: "equationBlock",
  group: "block",
  atom: true,
  selectable: true,
  addAttributes: () => ({ id: { default: null }, latex_math: { default: "" }, numbered: { default: undefined } }),
  parseHTML: () => [{ tag: "div[data-equation]" }],
  renderHTML: ({ node }) => ["div", { "data-equation": "", class: "readonly-node" }, `Persamaan: ${node.attrs.latex_math}`],
});

function inlineAtom(name: string, label: (attrs: Record<string, unknown>) => string, attrs: Record<string, { default: unknown }>) {
  return Node.create({
    name,
    group: "inline",
    inline: true,
    atom: true,
    selectable: true,
    addAttributes: () => attrs,
    parseHTML: () => [{ tag: `span[data-${name}]` }],
    renderHTML: ({ node }) => ["span", { [`data-${name}`]: "", class: "readonly-chip" }, label(node.attrs)],
  });
}

// Sitasi, referensi silang, dan catatan kaki (M6): read-only di M4 agar data tidak hilang.
export const Citation = inlineAtom("citation", (a) => `[sitasi${a.locator ? `, ${a.locator}` : ""}]`, {
  reference_ids: { default: [] },
  locator: { default: undefined },
  mode: { default: undefined },
});
export const CrossRef = inlineAtom("crossRef", (a) => `[ref: ${a.target_id}]`, { target_id: { default: "" } });
export const Footnote = inlineAtom("footnote", () => "[catatan kaki]", { content: { default: [] } });

export type FigureView = ComponentType<ReactNodeViewProps>;

export function createFigure(view: FigureView) {
  return Node.create({
    name: "figure",
    group: "block",
    atom: true,
    selectable: true,
    draggable: true,
    addAttributes: () => ({ id: { default: null }, asset_id: { default: "" }, caption: { default: "" }, width_ratio: { default: undefined } }),
    parseHTML: () => [{ tag: "figure[data-asset-id]" }],
    renderHTML: ({ HTMLAttributes }) => ["figure", mergeAttributes(HTMLAttributes)],
    addNodeView: () => ReactNodeViewRenderer(view),
  });
}

export function editorExtensions({ maxHeadingLevel, figureView }: { maxHeadingLevel: number; figureView: FigureView }): AnyExtension[] {
  const levels = ([1, 2, 3] as const).filter((l) => l <= maxHeadingLevel);
  return [
    StarterKit.configure({
      code: false,
      codeBlock: false,
      horizontalRule: false,
      strike: false,
      link: false,
      heading: { levels: levels.length ? [...levels] : [1] },
    }),
    Subscript,
    Superscript,
    CaptionedTable.configure({ resizable: false }),
    TableRow,
    ParagraphHeader,
    ParagraphCell,
    PageBreak,
    EquationBlock,
    Citation,
    CrossRef,
    Footnote,
    createFigure(figureView),
    BlockId,
  ];
}
