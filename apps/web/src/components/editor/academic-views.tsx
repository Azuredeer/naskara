"use client";

import { NodeViewWrapper, type ReactNodeViewProps } from "@tiptap/react";
import katex from "katex";
import { useEffect, useMemo, useRef, useState } from "react";
import { insertSnippet, MATH_PALETTE } from "@/lib/editor/math-palette";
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
  const area = useRef<HTMLTextAreaElement>(null);

  function insert(snippet: string) {
    const el = area.current;
    const start = el?.selectionStart ?? draft.length;
    const end = el?.selectionEnd ?? draft.length;
    const { text, caret } = insertSnippet(draft, start, end, snippet);
    setDraft(text);
    requestAnimationFrame(() => { el?.focus(); el?.setSelectionRange(caret, caret); });
  }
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
          <MathPalette onPick={insert} />
          <textarea
            ref={area}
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

/** Palet simbol & rumus: klik untuk menyisipkan di posisi kursor (tanpa perlu hafal LaTeX). */
function MathPalette({ onPick }: { onPick: (snippet: string) => void }) {
  const [tab, setTab] = useState(MATH_PALETTE[0].id);
  const group = MATH_PALETTE.find((g) => g.id === tab) ?? MATH_PALETTE[0];
  return (
    <div className="space-y-1.5">
      <div role="tablist" aria-label="Kelompok simbol" className="flex flex-wrap gap-1">
        {MATH_PALETTE.map((g) => (
          <button key={g.id} type="button" role="tab" aria-selected={g.id === tab} onClick={() => setTab(g.id)}
            className={`rounded-full border px-2.5 py-0.5 text-xs ${g.id === tab ? "border-ink bg-pop-yellow font-semibold" : "border-border bg-surface hover:bg-subtle"}`}>
            {g.title}
          </button>
        ))}
      </div>
      <div className={group.id === "rumus" ? "grid grid-cols-1 gap-1 sm:grid-cols-2" : "flex flex-wrap gap-1"}>
        {group.items.map((it) => (
          <button
            key={it.label}
            type="button"
            title={it.label}
            aria-label={`Sisipkan ${it.label}`}
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => onPick(it.snippet)}
            className={`flex items-center gap-2 rounded-md border border-border bg-surface px-2 hover:border-ink hover:bg-subtle ${group.id === "rumus" ? "h-auto min-h-10 justify-between overflow-hidden py-1 text-left" : "h-10 min-w-10 justify-center"}`}
          >
            {group.id === "rumus" && <span className="shrink-0 text-xs font-medium">{it.label}</span>}
            <span className={`pointer-events-none text-[13px] [&_.katex-display]:m-0 ${group.id === "rumus" ? "min-w-0 overflow-hidden" : "whitespace-nowrap"}`}
              dangerouslySetInnerHTML={{ __html: katex.renderToString(it.preview ?? it.snippet.replace("|", ""), { throwOnError: false, trust: false, strict: "ignore", output: "html" }) }} />
          </button>
        ))}
      </div>
    </div>
  );
}
