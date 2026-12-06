"use client";

import { NodeSelection, TextSelection } from "@tiptap/pm/state";
import { EditorContent, useEditor } from "@tiptap/react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { fromTiptap, toTiptap, type SchemaDoc } from "@/lib/editor/convert";
import { editorExtensions } from "@/lib/editor/extensions";
import { findNodePos, highlightKey } from "@/lib/editor/highlight-plugin";
import { numberingKey } from "@/lib/editor/numbering-plugin";
import { AcademicContext, type Academic } from "./academic-context";
import { CitationDialog, CrossRefDialog, FootnoteDialog, type CitationAttrs, type Target } from "./academic-dialogs";
import { CitationView, CrossRefView, EquationView, FootnoteView } from "./academic-views";
import { FigureView } from "./figure-view";
import { Toolbar } from "./toolbar";

export type AcademicBase = Omit<Academic, "openCitation" | "openCrossRef" | "openFootnote"> & { targets: Target[] };

const VIEWS = { figure: FigureView, equation: EquationView, citation: CitationView, crossRef: CrossRefView, footnote: FootnoteView };

/** Editor satu section. Di-mount ulang (key = id section) saat berpindah section. */
export function SectionEditor({
  content,
  maxHeadingLevel,
  onChange,
  label,
  academic,
  focus,
  header,
}: {
  content: SchemaDoc;
  maxHeadingLevel: number;
  onChange: (doc: SchemaDoc) => void;
  label: string;
  academic: AcademicBase;
  /** Node yang dituju (mis. dari panel Kelengkapan); `nonce` berubah setiap klik agar dapat dituju ulang. */
  focus?: { nodeId: string; nonce: number };
  /** Judul & panduan bagian, ditampilkan di dalam "kertas" di atas isi. */
  header?: React.ReactNode;
}) {
  const extensions = useMemo(() => editorExtensions({ maxHeadingLevel, views: VIEWS }), [maxHeadingLevel]);
  const editor = useEditor({
    extensions,
    content: toTiptap(content),
    immediatelyRender: false, // hindari ketidakcocokan hidrasi (SSR)
    editorProps: { attributes: { class: "doc-editor", "aria-label": label, role: "textbox", "aria-multiline": "true" } },
    onUpdate: ({ editor: e }) => onChange(fromTiptap(e.getJSON())),
  });

  const [citation, setCitation] = useState<{ pos?: number; attrs?: CitationAttrs } | null>(null);
  const [crossRef, setCrossRef] = useState(false);
  const [footnote, setFootnote] = useState<{ pos?: number; text?: string } | null>(null);

  // Nomor dari server -> dekorasi subjudul & judul tabel.
  useEffect(() => {
    if (editor && !editor.isDestroyed) editor.view.dispatch(editor.state.tr.setMeta(numberingKey, academic.numbering).setMeta("addToHistory", false));
  }, [editor, academic.numbering]);

  // Gulir ke node bermasalah, pilih, dan sorot sampai pengguna mengubah dokumen.
  useEffect(() => {
    if (!editor || editor.isDestroyed || !focus) return;
    const hit = findNodePos(editor.state.doc, focus.nodeId);
    if (!hit) return;
    const { state } = editor;
    const sel = hit.node.isAtom ? NodeSelection.create(state.doc, hit.pos) : TextSelection.near(state.doc.resolve(hit.pos + 1));
    editor.view.dispatch(state.tr.setSelection(sel).setMeta(highlightKey, focus.nodeId).setMeta("addToHistory", false));
    editor.view.focus();
    const dom = editor.view.nodeDOM(hit.pos);
    (dom instanceof HTMLElement ? dom : dom?.parentElement)?.scrollIntoView({ block: "center", behavior: "smooth" });
  }, [editor, focus]);

  const ctx: Academic = useMemo(
    () => ({
      ...academic,
      openCitation: (edit) => setCitation(edit ? { pos: edit.pos, attrs: edit.attrs as CitationAttrs } : {}),
      openCrossRef: () => setCrossRef(true),
      openFootnote: (edit) => setFootnote(edit ?? {}),
    }),
    [academic],
  );

  const replaceAt = useCallback(
    (pos: number, attrs: Record<string, unknown>) => {
      if (!editor) return;
      const node = editor.state.doc.nodeAt(pos);
      if (node) editor.view.dispatch(editor.state.tr.setNodeMarkup(pos, undefined, { ...node.attrs, ...attrs }));
    },
    [editor],
  );

  if (!editor) return <div className="doc-editor text-muted">Memuat editor…</div>;
  return (
    <AcademicContext value={ctx}>
      <div className="space-y-4">
        <Toolbar editor={editor} maxHeadingLevel={maxHeadingLevel} />
        {/* Lembar kertas: lebar nyaman dibaca, ruang tepi lega, tanpa kotak-kotak tambahan. */}
        <div className="paper rounded-xl border border-border/80 bg-surface px-6 py-10 sm:px-14 sm:py-14">
          {header}
          <EditorContent editor={editor} />
        </div>
      </div>
      {citation && (
        <CitationDialog
          open
          initial={citation.attrs}
          onClose={() => setCitation(null)}
          onSubmit={(attrs) => {
            if (citation.pos !== undefined) replaceAt(citation.pos, attrs);
            else editor.chain().focus().insertContent({ type: "citation", attrs }).run();
            setCitation(null);
          }}
        />
      )}
      <CrossRefDialog
        open={crossRef}
        targets={academic.targets}
        onClose={() => setCrossRef(false)}
        onSubmit={(id) => {
          editor.chain().focus().insertContent({ type: "crossRef", attrs: { target_id: id } }).run();
          setCrossRef(false);
        }}
      />
      {footnote && (
        <FootnoteDialog
          open
          initial={footnote.text}
          onClose={() => setFootnote(null)}
          onSubmit={(text) => {
            const attrs = { content: [{ type: "text", text }] };
            if (footnote.pos !== undefined) replaceAt(footnote.pos, attrs);
            else editor.chain().focus().insertContent({ type: "footnote", attrs }).run();
            setFootnote(null);
          }}
        />
      )}
    </AcademicContext>
  );
}
