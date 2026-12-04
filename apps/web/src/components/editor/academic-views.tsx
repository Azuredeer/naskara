"use client";

import { NodeViewWrapper, type ReactNodeViewProps } from "@tiptap/react";
import katex from "katex";
import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { formatCitation } from "@/lib/editor/citation-format";
import type { JSONNode } from "@/lib/editor/convert";
import { useAcademic } from "./academic-context";

/** Render KaTeX aman: trust=false (tanpa \href/\includegraphics/HTML), error ditampilkan, bukan dilempar. */
function renderMath(latex: string): string {
  return katex.renderToString(latex || "\\;", { displayMode: true, throwOnError: false, trust: false, strict: "ignore", maxExpand: 200, output: "html" });
}

export function EquationView({ node, updateAttributes, selected, deleteNode }: ReactNodeViewProps) {
  const { numbering, equationNumberRequired, equationAlign } = useAcademic();
  const latex = String(node.attrs.latex_math ?? "");
  const id = node.attrs.id as string | null;
  const numbered = equationNumberRequired || node.attrs.numbered !== false;
  const [editing, setEditing] = useState(!latex);
  const [draft, setDraft] = useState(latex);
  const [error, setError] = useState<string | null>(null);
  const html = useMemo(() => renderMath(editing ? draft : latex), [editing, draft, latex]);

  // Validasi allowlist renderer (server) saat mengetik.
  useEffect(() => {
    if (!editing || !draft.trim()) return;
    const t = setTimeout(async () => {
      const r = await api<{ ok: boolean; error: string | null }>("/math/check", { method: "POST", body: JSON.stringify({ latex: draft }) }).catch(() => null);
      setError(r && !r.ok ? r.error : null);
    }, 400);
    return () => clearTimeout(t);
  }, [draft, editing]);

  function save() {
    if (!draft.trim() || error) return;
    updateAttributes({ latex_math: draft.trim() });
    setEditing(false);
  }

  return (
    <NodeViewWrapper className={`equation-node ${selected ? "is-selected" : ""}`} data-drag-handle>
      <div className="flex items-center gap-3" contentEditable={false} onDoubleClick={() => setEditing(true)}>
        <div
          className={`min-w-0 flex-1 overflow-x-auto ${equationAlign.left ? "equation-left" : ""}`}
          style={equationAlign.left ? { paddingLeft: `${equationAlign.indentCm}cm` } : undefined}
          dangerouslySetInnerHTML={{ __html: html }}
        />
        {numbered && <span className="equation-number">{id && numbering[id] ? numbering[id].label : "(…)"}</span>}
      </div>
      {editing ? (
        <div contentEditable={false} className="mt-2 space-y-2 rounded-md border border-border bg-background p-2 font-sans text-sm">
          <textarea
            aria-label="Persamaan (LaTeX)"
            autoFocus
            rows={2}
            className={`w-full rounded border px-2 py-1 font-mono text-sm ${error ? "border-danger" : "border-border"}`}
            placeholder="mis. \bar{x} = \frac{1}{n} \sum_{i=1}^{n} x_i"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) save();
              if (e.key === "Escape") { setDraft(latex); setEditing(!latex); }
            }}
          />
          {error && <p role="alert" className="text-xs text-danger">{error}</p>}
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex items-center gap-1 text-xs">
              <input type="checkbox" checked={numbered} disabled={equationNumberRequired} onChange={(e) => updateAttributes({ numbered: e.target.checked ? undefined : false })} />
              Bernomor{equationNumberRequired && " (wajib menurut pedoman)"}
            </label>
            <span className="text-xs text-muted">Ctrl+Enter untuk selesai</span>
            <span className="flex-1" />
            {!latex && <button type="button" className="text-xs text-danger" onClick={() => deleteNode()}>Batal</button>}
            <button type="button" className="rounded bg-accent px-2 py-0.5 text-xs text-white disabled:opacity-50" disabled={!draft.trim() || !!error} onClick={save}>Selesai</button>
          </div>
        </div>
      ) : (
        <button type="button" contentEditable={false} className="equation-edit" onClick={() => { setDraft(latex); setEditing(true); }}>Ubah persamaan</button>
      )}
    </NodeViewWrapper>
  );
}

export function CitationView({ node, getPos, selected }: ReactNodeViewProps) {
  const { references, style, openCitation } = useAcademic();
  const ids = (node.attrs.reference_ids as string[]) ?? [];
  const text = formatCitation(ids.map((id) => references.find((r) => r.id === id)), node.attrs.mode as "parenthetical" | "narrative", node.attrs.locator as string | null, style);
  return (
    <NodeViewWrapper as="span" className={`citation-chip ${selected ? "is-selected" : ""}`} contentEditable={false}
      title="Klik untuk mengubah sitasi" onClick={() => openCitation({ pos: getPos() ?? 0, attrs: node.attrs })}>
      {text}
    </NodeViewWrapper>
  );
}

export function CrossRefView({ node, selected }: ReactNodeViewProps) {
  const { numbering } = useAcademic();
  const target = numbering[String(node.attrs.target_id)];
  return (
    <NodeViewWrapper as="span" className={`crossref-chip ${selected ? "is-selected" : ""} ${target ? "" : "is-missing"}`} contentEditable={false}
      title={target ? "Referensi silang (nomor diperbarui otomatis)" : "Target belum bernomor atau sudah dihapus"}>
      {target ? (target.kind === "heading" ? `Subbab ${target.label}` : target.label) : "[ref ?]"}
    </NodeViewWrapper>
  );
}

export function FootnoteView({ node, getPos, selected }: ReactNodeViewProps) {
  const { openFootnote } = useAcademic();
  const text = ((node.attrs.content as JSONNode[]) ?? []).map((c) => c.text ?? "").join("");
  return (
    <NodeViewWrapper as="span" className={`footnote-chip ${selected ? "is-selected" : ""}`} contentEditable={false}
      title={`Catatan kaki: ${text}`} onClick={() => openFootnote({ pos: getPos() ?? 0, text })}>
      *
    </NodeViewWrapper>
  );
}
