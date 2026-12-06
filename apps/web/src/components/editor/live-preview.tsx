"use client";

// Pratinjau langsung bagian yang sedang ditulis, dengan ukuran kertas, margin, huruf, spasi, indentasi, dan gaya judul
// dari template. Diperbarui setiap kali mengetik (tanpa menunggu PDF). Ini perkiraan: pemenggalan halaman, nomor
// halaman, dan halaman otomatis hanya ada di PDF.
import { type CSSProperties, Fragment, type ReactNode, useDeferredValue, useLayoutEffect, useRef, useState } from "react";
import type { Section } from "@/lib/doc-types";
import { type CitationStyle, formatCitation, type Reference } from "@/lib/editor/citation-format";
import type { JSONNode } from "@/lib/editor/convert";
import { PX_PER_MM, type PreviewStyle } from "@/lib/editor/preview-style";
import { pageBreaks, type FlowBlock } from "@/lib/editor/paginate";
import type { StructureItem } from "@/lib/types";
import type { NumberEntry } from "./academic-context";
import { assetUrl } from "./document-context";

type Ctx = { s: PreviewStyle; numbering: Record<string, NumberEntry>; refs: Map<string, Reference>; cite: CitationStyle; documentId: string; footnotes: number[] };

const pt = (v: number) => `${v}pt`;

export function LivePreview({ section, item, chapterNumber, style, numbering, references, citation, documentId }: {
  section: Section;
  item: StructureItem;
  chapterNumber?: string;
  style: PreviewStyle;
  numbering: Record<string, NumberEntry>;
  references: Reference[];
  citation: CitationStyle;
  documentId: string;
}) {
  const deferred = useDeferredValue(section); // mengetik tetap lancar; pratinjau menyusul
  const box = useRef<HTMLDivElement>(null);
  const flowRef = useRef<HTMLDivElement>(null);
  const [zoom, setZoom] = useState<"fit" | "real">("fit");
  const [boxW, setBoxW] = useState(400);
  const [breaks, setBreaks] = useState<number[]>([0]);

  const { margin: m } = style;
  const pageW = style.pageWidthMm * PX_PER_MM;
  const pageH = style.pageHeightMm * PX_PER_MM;
  const contentW = (style.pageWidthMm - m.left - m.right) * PX_PER_MM;
  const contentH = (style.pageHeightMm - m.top - m.bottom) * PX_PER_MM;
  const lineH = style.fontPt * 1.2 * style.lineSpacing * (96 / 72);
  const line = style.linePt;
  const scale = zoom === "real" ? 1 : Math.min(1, (boxW - 8) / pageW);

  // Ukur aliran konten (tersembunyi, lebar = area tulis sebenarnya) lalu tentukan titik potong halaman.
  useLayoutEffect(() => {
    const el = flowRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => {
      const kids = Array.from(el.children) as HTMLElement[];
      const blocks = kids.map((k) => ({ top: k.offsetTop, height: k.offsetHeight, kind: (k.dataset.kind ?? "text") as FlowBlock["kind"] }));
      setBreaks(pageBreaks(blocks, contentH, lineH));
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [contentH, lineH]);
  useLayoutEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setBoxW(el.clientWidth));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const ctx: Ctx = { s: style, numbering, refs: new Map(references.map((r) => [r.id, r])), cite: citation, documentId, footnotes: [] };
  const title = (item.title_locked ? item.title : deferred.title || item.title) ?? "";

  let heading: ReactNode = null;
  if (item.render_as === "chapter") {
    heading = (
      <div style={{ textAlign: style.chapter.align, fontWeight: 700, fontSize: pt(style.chapter.fontPt), lineHeight: 1.2, paddingBottom: pt(style.chapter.afterLines * line) }}>
        {chapterNumber && <div style={{ marginBottom: pt(line * 0.2) }}>{chapterNumber}</div>}
        <div>{style.chapter.uppercase ? title.toUpperCase() : title}</div>
      </div>
    );
  } else if (item.render_as === "appendix") {
    heading = <div style={{ fontWeight: 700, paddingBottom: pt(line) }}>{numbering[deferred.id]?.label ?? "Lampiran"}. {title}</div>;
  } else if (title) {
    heading = <div style={{ textAlign: "center", fontWeight: 700, fontSize: pt(style.chapter.fontPt), lineHeight: 1.2, paddingBottom: pt(style.chapter.afterLines * line) }}>{title.toUpperCase()}</div>;
  }

  const blocks = deferred.content.content ?? [];
  const flowStyle: CSSProperties = {
    width: contentW, fontFamily: style.fontFamily, fontSize: pt(style.fontPt), lineHeight: style.lineSpacing * 1.2,
    textAlign: style.align, color: "#111", display: "flow-root",
  };
  // Setiap blok dibungkus agar bisa diukur; jenis menentukan cara pemotongan halaman.
  const flow = (
    <>
      {heading && <div data-kind="atomic">{heading}</div>}
      {blocks.map((n, i) => (
        <div key={String(n.attrs?.id ?? i)} data-kind={kindOf(n.type)} style={{ display: "flow-root" }}>
          {block(n, ctx, i === 0 || blocks[i - 1]?.type === "heading", item.render_as === "abstract")}
        </div>
      ))}
    </>
  );

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted">
          {style.pageWidthMm === 210 ? "A4" : `${style.pageWidthMm}×${style.pageHeightMm} mm`} · margin {m.top / 10}/{m.right / 10}/{m.bottom / 10}/{m.left / 10} cm · {style.fontPt} pt · spasi {style.lineSpacing} · {breaks.length} halaman
        </p>
        <div role="group" aria-label="Zoom pratinjau" className="inline-flex rounded-full border-2 border-ink bg-surface p-0.5 text-xs">
          {([["fit", "Pas lebar"], ["real", "100%"]] as const).map(([id, label]) => (
            <button key={id} type="button" aria-pressed={zoom === id} onClick={() => setZoom(id)}
              className={`rounded-full px-2.5 py-0.5 ${zoom === id ? "bg-pop-yellow font-semibold" : ""}`}>{label}</button>
          ))}
        </div>
      </div>
      <div ref={box} role="region" aria-label="Pratinjau halaman" className="overflow-x-auto rounded-lg bg-[#e7e3d8] p-1">
        {/* Aliran tersembunyi untuk pengukuran (lebar area tulis sebenarnya) */}
        <div aria-hidden style={{ position: "absolute", visibility: "hidden", pointerEvents: "none", left: -10000, top: 0 }}>
          <div ref={flowRef} style={{ ...flowStyle, position: "relative" }}>{flow}</div>
        </div>
        <div style={{ zoom: scale, width: pageW }} className="mx-auto space-y-3 py-1">
          {breaks.map((start, i) => {
            const end = breaks[i + 1];
            const h = end !== undefined ? end - start : contentH;
            return (
              <div key={i} className="relative bg-white shadow-[0_1px_3px_rgb(0_0_0/0.25)]" style={{ width: pageW, height: pageH, padding: `${m.top}mm ${m.right}mm ${m.bottom}mm ${m.left}mm` }}>
                <div style={{ height: Math.min(h, contentH), overflow: "hidden" }}>
                  <div aria-hidden={i > 0} style={{ ...flowStyle, transform: `translateY(${-start}px)` }}>{flow}</div>
                </div>
                <span className="absolute inset-x-0 text-center text-[10pt] text-black/50" style={{ bottom: `${Math.max(m.bottom / 2, 8)}mm`, fontFamily: style.fontFamily }}>{i + 1}</span>
              </div>
            );
          })}
        </div>
      </div>
      <p className="text-xs text-muted">Perkiraan sangat dekat dengan PDF (ukuran kertas, margin, huruf, spasi, pemotongan halaman). Nomor halaman di sini dihitung per bagian; nomor akhir ada di PDF.</p>
    </div>
  );
}

function kindOf(type: string): FlowBlock["kind"] {
  if (type === "heading") return "heading";
  if (["table", "figure", "equation", "page_break"].includes(type)) return "atomic";
  return "text";
}

function block(n: JSONNode, c: Ctx, afterHeading: boolean, abstract: boolean): ReactNode {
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
      return (
        <figure key={key} style={{ margin: `${pt(line)} 0`, lineHeight: 1.2 }}>
          {(label || caption) && <figcaption style={{ textAlign: "center", marginBottom: pt(4) }}>{label ? `${label}. ` : ""}{caption}</figcaption>}
          <table style={{ borderCollapse: "collapse", width: `${(typeof n.attrs?.width_ratio === "number" ? n.attrs.width_ratio : 1) * 100}%`, margin: "0 auto", tableLayout: "fixed", fontSize: "0.92em" }}>
            {Array.isArray(n.attrs?.col_widths) && (
              <colgroup>{(n.attrs.col_widths as number[]).map((w, i) => <col key={i} style={{ width: `${w * 100}%` }} />)}</colgroup>
            )}
            <tbody>
              {(n.content ?? []).map((row, r) => (
                <tr key={r}>{(row.content ?? []).map((cell, i) => <td key={i} style={{ border: "0.5pt solid #333", padding: "1pt 3pt", textAlign: "left" }}>{(cell.content ?? []).map((b) => inline(b.content, c))}</td>)}</tr>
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
          <code style={{ flex: 1, textAlign: "center", fontSize: "0.9em" }}>{String(n.attrs?.latex_math ?? "")}</code>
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

function inline(nodes: JSONNode[] | undefined, c: Ctx): ReactNode[] {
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
