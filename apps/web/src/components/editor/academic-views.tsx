"use client";

import { NodeViewWrapper, type ReactNodeViewProps } from "@tiptap/react";
import katex from "katex";
import "katex/dist/katex.min.css"; // hanya di halaman yang menampilkan rumus
import { useEffect, useMemo, useRef, useState } from "react";
import { insertSnippet, MATH_PALETTE } from "@/lib/editor/math-palette";
import { hasEmptyBox, paletteToMathLive } from "@/lib/editor/mathlive";
import { MathField, type MathFieldHandle } from "./math-field";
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
  // Rumus sebelum mulai diubah: tujuan "Batal"/Esc, karena selama mengetik rumus yang valid langsung dikirim ke dokumen.
  const [original, setOriginal] = useState(latex);
  // Hasil cek server berlaku hanya untuk teks yang dicek (tidak perlu setState di dalam effect saat teks berubah).
  const [check, setCheck] = useState<{ latex: string; error: string | null } | null>(null);
  // "visual": isi kotak-kotak rumus langsung; "latex": ketik kode LaTeX (untuk yang sudah terbiasa).
  const [mode, setMode] = useState<"visual" | "latex">("visual");
  const area = useRef<HTMLTextAreaElement>(null);
  const visual = useRef<MathFieldHandle>(null);
  const emptyBox = hasEmptyBox(draft);
  const error = editing && !emptyBox && check?.latex === draft ? check.error : null;

  function insert(snippet: string) {
    if (mode === "visual") { visual.current?.insert(paletteToMathLive(snippet)); return; }
    const el = area.current;
    const start = el?.selectionStart ?? draft.length;
    const end = el?.selectionEnd ?? draft.length;
    const { text, caret } = insertSnippet(draft, start, end, snippet);
    setDraft(text);
    requestAnimationFrame(() => { el?.focus(); el?.setSelectionRange(caret, caret); });
  }
  const html = useMemo(() => renderMath(editing ? draft.replace(/\\placeholder(\[[^\]]*\])?\{[^{}]*\}/g, "\\square") : latex), [editing, draft, latex]);

  // Validasi allowlist renderer (server) saat mengetik.
  useEffect(() => {
    if (!editing || !draft.trim() || hasEmptyBox(draft)) return;
    const t = setTimeout(async () => {
      const r = await api<{ ok: boolean; error: string | null }>("/math/check", { method: "POST", body: JSON.stringify({ latex: draft }) }).catch(() => null);
      setCheck({ latex: draft, error: r && !r.ok ? r.error : null });
    }, 400);
    return () => clearTimeout(t);
  }, [draft, editing]);

  // Rumus yang sudah lolos cek langsung masuk dokumen, jadi preview halaman ikut berubah selagi kotak diisi.
  useEffect(() => {
    if (!editing || !check || check.latex !== draft || check.error || hasEmptyBox(draft)) return;
    if (draft.trim() && draft.trim() !== latex) updateAttributes({ latex_math: draft.trim() });
  }, [check, draft, editing, latex, updateAttributes]);

  function save() {
    if (!draft.trim() || error || hasEmptyBox(draft)) return;
    updateAttributes({ latex_math: draft.trim() });
    setEditing(false);
  }

  function cancel() {
    if (latex !== original) updateAttributes({ latex_math: original });
    setDraft(original);
    setEditing(!original);
  }

  function startEditing() {
    setOriginal(latex);
    setDraft(latex);
    setEditing(true);
  }

  return (
    <NodeViewWrapper className={`equation-node ${selected ? "is-selected" : ""}`} data-drag-handle>
      <div className="flex items-center gap-3" contentEditable={false} onDoubleClick={() => !editing && startEditing()}>
        <div
          className={`min-w-0 flex-1 overflow-x-auto ${equationAlign.left ? "equation-left" : ""}`}
          style={equationAlign.left ? { paddingLeft: `${equationAlign.indentCm}cm` } : undefined}
          dangerouslySetInnerHTML={{ __html: html }}
        />
        {numbered && <span className="equation-number">{id && numbering[id] ? numbering[id].label : "(…)"}</span>}
      </div>
      {editing ? (
        <div contentEditable={false} className="mt-2 space-y-2 rounded-md border border-border bg-background p-2 font-sans text-sm">
          <div role="tablist" aria-label="Cara mengisi persamaan" className="inline-flex rounded-lg bg-subtle p-0.5 text-xs">
            {([["visual", "Isi langsung"], ["latex", "Kode LaTeX"]] as const).map(([id, lbl]) => (
              <button key={id} type="button" role="tab" aria-selected={mode === id} onClick={() => setMode(id)}
                className={`rounded-md px-3 py-1 transition-colors ${mode === id ? "bg-surface font-medium text-foreground shadow-card" : "text-muted hover:text-foreground"}`}>{lbl}</button>
            ))}
          </div>
          <MathPalette onPick={insert} />
          {mode === "visual" ? (
            <>
              <MathField ref={visual} value={draft} onChange={setDraft} invalid={!!error} onSubmit={save}
                onCancel={cancel} />
              <p className="text-xs text-muted">
                Ketik langsung: <kbd>/</kbd> untuk pecahan, <kbd>^</kbd> pangkat, <kbd>_</kbd> indeks, <kbd>Tab</kbd> pindah ke kotak berikutnya. Preview halaman ikut berubah begitu rumusnya lengkap.
              </p>
            </>
          ) : (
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
                if (e.key === "Escape") cancel();
              }}
            />
          )}
          {emptyBox && <p role="status" className="text-xs text-warning">Masih ada kotak kosong (□). Isi dulu sebelum selesai.</p>}
          {error && <p role="alert" className="text-xs text-danger">{error}</p>}
          <div className="flex flex-wrap items-center gap-3">
            <label className="flex items-center gap-1 text-xs">
              <input type="checkbox" checked={numbered} disabled={equationNumberRequired} onChange={(e) => updateAttributes({ numbered: e.target.checked ? undefined : false })} />
              Bernomor{equationNumberRequired && " (wajib menurut pedoman)"}
            </label>
            <span className="text-xs text-muted">Ctrl+Enter untuk selesai</span>
            <span className="flex-1" />
            {original ? (
              <button type="button" className="text-xs text-muted hover:text-foreground" onClick={cancel}>Batal</button>
            ) : (
              <button type="button" className="text-xs text-danger" onClick={() => deleteNode()}>Batal</button>
            )}
            <button type="button" className="rounded bg-accent px-2 py-0.5 text-xs text-white disabled:opacity-50" disabled={!draft.trim() || !!error || emptyBox} onClick={save}>Selesai</button>
          </div>
        </div>
      ) : (
        <button type="button" contentEditable={false} className="equation-edit" onClick={startEditing}>Ubah persamaan</button>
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
  const formulas = group.id === "rumus" || group.id === "isian";
  return (
    <div className="space-y-1.5">
      <div role="tablist" aria-label="Kelompok simbol" className="flex flex-wrap gap-1">
        {MATH_PALETTE.map((g) => (
          <button key={g.id} type="button" role="tab" aria-selected={g.id === tab} onClick={() => setTab(g.id)}
            className={`rounded-md px-2.5 py-1 text-xs transition-colors ${g.id === tab ? "bg-accent-soft font-medium text-accent" : "text-muted hover:bg-subtle hover:text-foreground"}`}>
            {g.title}
          </button>
        ))}
      </div>
      <div className={formulas ? "grid grid-cols-1 gap-1 sm:grid-cols-2" : "flex flex-wrap gap-1"}>
        {group.items.map((it) => (
          <button
            key={it.label}
            type="button"
            title={it.label}
            aria-label={`Sisipkan ${it.label}`}
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => onPick(it.snippet)}
            className={`flex items-center gap-2 rounded-md border border-border bg-surface px-2 hover:border-border-strong hover:bg-subtle ${formulas ? "h-auto min-h-10 justify-between overflow-hidden py-1 text-left" : "h-10 min-w-10 justify-center"}`}
          >
            {formulas && <span className="shrink-0 text-xs font-medium">{it.label}</span>}
            <span className={`pointer-events-none text-[13px] [&_.katex-display]:m-0 ${formulas ? "min-w-0 overflow-hidden" : "whitespace-nowrap"}`}
              dangerouslySetInnerHTML={{ __html: katex.renderToString(it.preview ?? it.snippet.replace("|", ""), { throwOnError: false, trust: false, strict: "ignore", output: "html" }) }} />
          </button>
        ))}
      </div>
    </div>
  );
}
