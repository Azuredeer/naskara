// Ekstensi Tiptap yang dibatasi pada node & mark document.schema.json.
import { Extension, Node, mergeAttributes, type AnyExtension } from "@tiptap/core";
import { Subscript } from "@tiptap/extension-subscript";
import { Superscript } from "@tiptap/extension-superscript";
import { Table, TableCell, TableHeader, TableRow } from "@tiptap/extension-table";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { ReactNodeViewRenderer, type ReactNodeViewProps } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import type { ComponentType } from "react";
import { BLOCK_ID_TYPES, newId } from "./convert";
import { IssueHighlight } from "./highlight-plugin";
import { Numbering } from "./numbering-plugin";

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
      numbered: { default: true, parseHTML: (el) => el.getAttribute("data-numbered") !== "false", renderHTML: (a) => (a.numbered === false ? { "data-numbered": "false" } : {}) },
      // Lebar tabel terhadap lebar halaman (1 = penuh); di PDF tidak pernah melebihi margin.
      width_ratio: { default: 1, parseHTML: (el) => Number(el.getAttribute("data-width") ?? 1), renderHTML: (a) => (a.width_ratio && a.width_ratio < 1 ? { "data-width": String(a.width_ratio) } : {}) },
      // Gaya garis (lib/editor/table-style.ts); editor menampilkannya lewat atribut data-border.
      border_style: { default: "three_line", parseHTML: (el) => el.getAttribute("data-border") ?? "three_line", renderHTML: (a) => ({ "data-border": a.border_style || "three_line" }) },
    };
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

export type NodeViews = {
  figure: FigureView;
  equation: FigureView;
  citation: FigureView;
  crossRef: FigureView;
  footnote: FigureView;
};

function blockAtom(name: string, attrs: Record<string, { default: unknown }>, view: FigureView) {
  return Node.create({
    name,
    group: "block",
    atom: true,
    selectable: true,
    draggable: true,
    addAttributes: () => attrs,
    parseHTML: () => [{ tag: `div[data-${name}]` }],
    renderHTML: ({ HTMLAttributes }) => ["div", mergeAttributes(HTMLAttributes, { [`data-${name}`]: "" })],
    addNodeView: () => ReactNodeViewRenderer(view),
  });
}

function inlineAtom(name: string, attrs: Record<string, { default: unknown }>, view: FigureView) {
  return Node.create({
    name,
    group: "inline",
    inline: true,
    atom: true,
    selectable: true,
    addAttributes: () => attrs,
    parseHTML: () => [{ tag: `span[data-${name}]` }],
    renderHTML: ({ HTMLAttributes }) => ["span", mergeAttributes(HTMLAttributes, { [`data-${name}`]: "" })],
    addNodeView: () => ReactNodeViewRenderer(view, { as: "span" }),
  });
}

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

export function editorExtensions({ maxHeadingLevel, views }: { maxHeadingLevel: number; views: NodeViews }): AnyExtension[] {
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
    CaptionedTable.configure({ resizable: true, cellMinWidth: 40 }),
    TableRow,
    ParagraphHeader,
    ParagraphCell,
    PageBreak,
    blockAtom("equationBlock", { id: { default: null }, latex_math: { default: "" }, numbered: { default: undefined } }, views.equation),
    inlineAtom("citation", { reference_ids: { default: [] }, locator: { default: undefined }, mode: { default: undefined } }, views.citation),
    inlineAtom("crossRef", { target_id: { default: "" } }, views.crossRef),
    inlineAtom("footnote", { content: { default: [] } }, views.footnote),
    createFigure(views.figure),
    Numbering,
    IssueHighlight,
    BlockId,
  ];
}
