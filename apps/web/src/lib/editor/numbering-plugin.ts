// Menampilkan nomor yang akan dicetak (dari API /numbering) sebagai dekorasi: subjudul "2.1" dan
// judul tabel "Tabel 2.1". Nomor diperbarui setelah dokumen tersimpan.
import { Extension } from "@tiptap/core";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";

export type NumberMap = Record<string, { kind: string; number: string; label: string }>;
export const numberingKey = new PluginKey<NumberMap>("numbering");

export const Numbering = Extension.create({
  name: "numbering",
  addProseMirrorPlugins() {
    return [
      new Plugin<NumberMap>({
        key: numberingKey,
        state: {
          init: () => ({}),
          apply: (tr, value) => (tr.getMeta(numberingKey) as NumberMap | undefined) ?? value,
        },
        props: {
          decorations(state) {
            const map = numberingKey.getState(state) ?? {};
            const decos: Decoration[] = [];
            state.doc.descendants((node, pos) => {
              const id = node.attrs.id as string | undefined;
              if (node.type.name === "heading" && id && map[id]) {
                decos.push(Decoration.widget(pos + 1, () => {
                  const el = document.createElement("span");
                  el.className = "heading-number";
                  el.textContent = `${map[id].number} `;
                  el.contentEditable = "false";
                  return el;
                }, { side: -1, key: `hn-${id}-${map[id].number}` }));
              }
              if (node.type.name === "table") {
                const cap = String(node.attrs.caption ?? "").trim();
                const numbered = node.attrs.numbered !== false;
                const label = id && map[id] ? map[id].label : "Tabel …";
                decos.push(Decoration.widget(pos, () => {
                  const el = document.createElement("div");
                  el.contentEditable = "false";
                  if (!numbered) {
                    el.className = "table-caption table-caption-plain";
                    el.textContent = "Tabel tanpa nomor (tidak masuk Daftar Tabel)";
                  } else {
                    el.className = cap ? "table-caption" : "table-caption table-caption-missing";
                    el.textContent = cap ? `${label}. ${cap}` : "Tabel belum berjudul — klik tabel lalu isi judul di panel";
                  }
                  return el;
                }, { side: -1, key: `cap-${id}-${cap}-${numbered}-${label}` }));
                return false;
              }
              return true;
            });
            return DecorationSet.create(state.doc, decos);
          },
        },
      }),
    ];
  },
});
