"use client";

// Penggambar blok dokumen untuk preview (paragraf, subjudul, daftar, tabel, gambar, persamaan, sitasi) dengan
// ukuran huruf, spasi, indentasi, dan gaya judul dari template. Dipakai oleh document-preview.tsx.
import katex from "katex";
import "katex/dist/katex.min.css"; // hanya di halaman yang menampilkan rumus
import type { ReactNode } from "react";
import { type CitationStyle, formatCitation, type Reference } from "@/lib/editor/citation-format";
import type { JSONNode } from "@/lib/editor/convert";
import type { PreviewStyle } from "@/lib/editor/preview-style";
import { borderStyleOf, cellBorder } from "@/lib/editor/table-style";
import type { FlowBlock } from "@/lib/editor/paginate";
import type { NumberEntry } from "./academic-context";
import { assetUrl } from "./document-context";

export type Ctx = { s: PreviewStyle; numbering: Record<string, NumberEntry>; refs: Map<string, Reference>; cite: CitationStyle; documentId: string; footnotes: number[] };

export const pt = (v: number) => `${v}pt`;

// KaTeX cukup dihitung sekali per rumus: preview dibangun ulang saat mengetik, rumusnya jarang berubah.
const MATH_CACHE = new Map<string, string>();
function mathHtml(latex: string): string {
  let html = MATH_CACHE.get(latex);
  if (html === undefined) {
    html = katex.renderToString(`\\displaystyle ${latex}`, { displayMode: false, throwOnError: false, trust: false, strict: "ignore", maxExpand: 200, output: "html" });
    if (MATH_CACHE.size > 500) MATH_CACHE.clear();
    MATH_CACHE.set(latex, html);
  }
  return html;
}

export function kindOf(type: string): FlowBlock["kind"] {
  if (type === "heading") return "heading";
  if (["table", "figure", "equation", "page_break"].includes(type)) return "atomic";
  return "text";
}

export function block(n: JSONNode, c: Ctx, afterHeading: boolean, abstract: boolean): ReactNode {
  const { s } = c;
  const key = String(n.attrs?.id ?? "b");
  const line = s.linePt;
  switch (n.type) {
    case "paragraph": {
      const indent = afterHeading && !s.indentAfterHeading ? 0 : s.indentMm;
      return (
        <p key={key} style={{ margin: 0, marginBottom: pt(s.spaceAfterPt), textIndent: `${abstract ? 0 : indent}mm`, lineHeight: abstract ? 1.2 : undefined, minHeight: "1em" }}>
          {inline(n.content, c)}
        </p>
      );
    }
    case "heading": {
      const lvl = Number(n.attrs?.level ?? 1);
      const num = c.numbering[String(n.attrs?.id)]?.number;
      const sec = lvl === 1 ? s.section : s.subsection;
      const text = inline(n.content, c);
      return (
        <div key={key} style={{ fontWeight: 700, textAlign: "left", fontSize: lvl === 1 ? pt(s.section.fontPt) : undefined, lineHeight: 1.2, marginTop: pt(sec.beforeLines * line), marginBottom: pt(sec.afterLines * line), textTransform: lvl === 1 && s.section.uppercase ? "uppercase" : undefined }}>
          {num && <span style={{ marginRight: "0.75em" }}>{num}</span>}
          {text}
        </div>
      );
    }
    case "bullet_list":
    case "ordered_list": {
      const Tag = n.type === "bullet_list" ? "ul" : "ol";
      return <Tag key={key} style={{ margin: 0, paddingLeft: `${s.indentMm}mm`, listStyle: n.type === "bullet_list" ? "disc" : "decimal" }}>{(n.content ?? []).map((li, i) => <li key={i}>{(li.content ?? []).map((b) => (b.type === "paragraph" ? <span key={String(b.attrs?.id)}>{inline(b.content, c)}</span> : block(b, c, false, abstract)))}</li>)}</Tag>;
    }
    case "blockquote":
      return <div key={key} style={{ margin: `0 0 0 ${s.indentMm}mm`, lineHeight: s.quoteSpacing * 1.2 }}>{(n.content ?? []).map((b) => block(b, { ...c, s: { ...s, indentMm: 0 } }, true, abstract))}</div>;
    case "table": {
      const label = c.numbering[String(n.attrs?.id)]?.label;
      const caption = String(n.attrs?.caption ?? "");
      const rows = n.content ?? [];
      const border = borderStyleOf(n.attrs);
      let headRows = 0;
      while (headRows < rows.length && (rows[headRows].content ?? []).every((cell) => cell.attrs?.header)) headRows++;
      return (
        <figure key={key} style={{ margin: `${pt(line)} 0`, lineHeight: 1.2 }}>
          {(label || caption) && <figcaption style={{ textAlign: "center", marginBottom: pt(4) }}>{label ? `${label}. ` : ""}{caption}</figcaption>}
          <table style={{ borderCollapse: "collapse", width: `${(typeof n.attrs?.width_ratio === "number" ? n.attrs.width_ratio : 1) * 100}%`, margin: "0 auto", tableLayout: "fixed", fontSize: "0.92em" }}>
            {Array.isArray(n.attrs?.col_widths) && (
              <colgroup>{(n.attrs.col_widths as number[]).map((w, i) => <col key={i} style={{ width: `${w * 100}%` }} />)}</colgroup>
            )}
            <tbody>
              {rows.map((row, r) => (
                <tr key={r}>{(row.content ?? []).map((cell, i) => (
                  <td key={i} colSpan={Number(cell.attrs?.colspan) || 1}
                    style={{ ...cellBorder(border, r, rows.length, headRows), padding: "1pt 3pt", textAlign: "left", fontWeight: cell.attrs?.header ? 700 : undefined }}>
                    {(cell.content ?? []).some((b) => b.content?.length) ? (cell.content ?? []).map((b) => inline(b.content, c)) : " "}
                  </td>
                ))}</tr>
              ))}
            </tbody>
          </table>
        </figure>
      );
    }
    case "figure": {
      const label = c.numbering[String(n.attrs?.id)]?.label;
      const ratio = typeof n.attrs?.width_ratio === "number" ? n.attrs.width_ratio : 0.8;
      return (
        <figure key={key} style={{ margin: `${pt(line)} 0`, textAlign: "center", lineHeight: 1.2 }}>
          {/* eslint-disable-next-line @next/next/no-img-element -- aset dokumen privat lewat API, bukan gambar statis */}
          {n.attrs?.asset_id ? <img src={assetUrl(c.documentId, String(n.attrs.asset_id))} alt="" style={{ width: `${ratio * 100}%`, display: "inline-block" }} /> : null}
          <figcaption style={{ marginTop: pt(4) }}>{label ? `${label}. ` : ""}{String(n.attrs?.caption ?? "")}</figcaption>
        </figure>
      );
    }
    case "equation": {
      const num = c.numbering[String(n.attrs?.id)]?.number;
      return (
        <div key={key} style={{ display: "flex", alignItems: "center", margin: `${pt(line / 2)} 0` }}>
          <span
            className="preview-math"
            style={{ flex: 1, textAlign: s.equation.left ? "left" : "center", paddingLeft: s.equation.left ? `${s.equation.indentMm}mm` : 0, overflow: "hidden" }}
            // KaTeX aman: trust=false (tanpa \href/HTML), error ditampilkan sebagai teks merah, bukan dilempar.
            dangerouslySetInnerHTML={{ __html: mathHtml(String(n.attrs?.latex_math ?? "")) }}
          />
          {num && <span>({num})</span>}
        </div>
      );
    }
    case "page_break":
      return <div key={key} style={{ borderTop: "1px dashed #94a3b8", margin: `${pt(line)} 0`, textAlign: "center", fontSize: "8pt", color: "#64748b" }}>halaman baru</div>;
    default:
      return null;
  }
}

export function inline(nodes: JSONNode[] | undefined, c: Ctx): ReactNode[] {
  return (nodes ?? []).map((n, i) => {
    switch (n.type) {
      case "text": {
        let el: ReactNode = n.text;
        for (const m of n.marks ?? []) {
          if (m.type === "bold") el = <strong>{el}</strong>;
          else if (m.type === "italic") el = <em>{el}</em>;
          else if (m.type === "underline") el = <u>{el}</u>;
          else if (m.type === "superscript") el = <sup>{el}</sup>;
          else if (m.type === "subscript") el = <sub>{el}</sub>;
        }
        return <span key={i}>{el}</span>;
      }
      case "hard_break":
        return <br key={i} />;
      case "citation": {
        const ids = (n.attrs?.reference_ids as string[] | undefined) ?? [];
        return <span key={i}>{formatCitation(ids.map((id) => c.refs.get(id)), n.attrs?.mode as "parenthetical" | "narrative" | undefined, n.attrs?.locator as string | undefined, c.cite)}</span>;
      }
      case "cross_ref":
        return <span key={i}>{c.numbering[String(n.attrs?.target_id)]?.label ?? "??"}</span>;
      case "footnote":
        c.footnotes.push(i);
        return <sup key={i}>{c.footnotes.length}</sup>;
      default:
        return null;
    }
  });
}
