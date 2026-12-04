"use client";

import { EditorContent, useEditor } from "@tiptap/react";
import { useMemo } from "react";
import { fromTiptap, toTiptap, type SchemaDoc } from "@/lib/editor/convert";
import { editorExtensions } from "@/lib/editor/extensions";
import { FigureView } from "./figure-view";
import { Toolbar } from "./toolbar";

/** Editor satu section. Di-mount ulang (key = id section) saat berpindah section. */
export function SectionEditor({
  content,
  maxHeadingLevel,
  onChange,
  label,
}: {
  content: SchemaDoc;
  maxHeadingLevel: number;
  onChange: (doc: SchemaDoc) => void;
  label: string;
}) {
  const extensions = useMemo(() => editorExtensions({ maxHeadingLevel, figureView: FigureView }), [maxHeadingLevel]);
  const editor = useEditor({
    extensions,
    content: toTiptap(content),
    immediatelyRender: false, // hindari ketidakcocokan hidrasi (SSR)
    editorProps: { attributes: { class: "doc-editor", "aria-label": label, role: "textbox", "aria-multiline": "true" } },
    onUpdate: ({ editor: e }) => onChange(fromTiptap(e.getJSON())),
  });
  if (!editor) return <div className="doc-editor text-muted">Memuat editor…</div>;
  return (
    <div className="rounded-lg border border-border bg-surface">
      <Toolbar editor={editor} maxHeadingLevel={maxHeadingLevel} />
      <EditorContent editor={editor} />
    </div>
  );
}
