// Menyorot node bermasalah (dari panel Kelengkapan atau error render) dengan dekorasi sementara.
import { Extension } from "@tiptap/core";
import type { Node as PMNode } from "@tiptap/pm/model";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";

export const highlightKey = new PluginKey<string | null>("issueHighlight");

/** Posisi node dengan attrs.id tertentu (block maupun inline), atau null. */
export function findNodePos(doc: PMNode, id: string): { pos: number; node: PMNode } | null {
  let found: { pos: number; node: PMNode } | null = null;
  doc.descendants((node, pos) => {
    if (found) return false;
    if (node.attrs.id === id) {
      found = { pos, node };
      return false;
    }
    return true;
  });
  return found;
}

export const IssueHighlight = Extension.create({
  name: "issueHighlight",
  addProseMirrorPlugins() {
    return [
      new Plugin<string | null>({
        key: highlightKey,
        state: {
          init: () => null,
          apply: (tr, value) => {
            const meta = tr.getMeta(highlightKey) as string | null | undefined;
            if (meta !== undefined) return meta;
            return tr.docChanged ? null : value; // sorotan hilang begitu pengguna mulai memperbaiki
          },
        },
        props: {
          decorations(state) {
            const id = highlightKey.getState(state);
            const hit = id ? findNodePos(state.doc, id) : null;
            if (!hit) return null;
            return DecorationSet.create(state.doc, [Decoration.node(hit.pos, hit.pos + hit.node.nodeSize, { class: "issue-highlight" })]);
          },
        },
      }),
    ];
  },
});
