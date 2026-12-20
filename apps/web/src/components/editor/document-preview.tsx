"use client";

// Preview seluruh dokumen: halaman judul sampai biodata, termasuk halaman otomatis (pengesahan, pernyataan,
// daftar isi/tabel/gambar/lampiran, daftar pustaka). Setiap bagian dimulai di halaman baru seperti PDF; isi panjang
// dipotong per halaman (paginate.ts). Nomor halaman: romawi kecil untuk bagian awal, angka mulai BAB I.
import { type CSSProperties, Fragment, memo, type ReactNode, useDeferredValue, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { Metadata, Section } from "@/lib/doc-types";
import { type CitationStyle, formatReferenceLine, type Reference } from "@/lib/editor/citation-format";
import type { JSONNode } from "@/lib/editor/convert";
import { type FlowBlock, pageBreaks } from "@/lib/editor/paginate";
import { PX_PER_MM, type PreviewStyle } from "@/lib/editor/preview-style";
import { type OutlineEntry, roman } from "@/lib/editor/section-guide";
import type { StructureItem } from "@/lib/types";
import type { NumberEntry } from "./academic-context";
import { block, type Ctx, kindOf, pt } from "./live-preview";

type Rules = Record<string, { value: unknown } | undefined>;
type Target = { id: string; kind: string; label: string; text: string };
type Layout = { pages: number; anchors: Record<string, number> };
// `list`: halaman daftar (daftar isi/tabel/gambar/lampiran/pustaka); isinya dibangun setelah nomor halaman dihitung.
type Item = { key: string; openId: string; front: boolean; hidePage: boolean; flow: ReactNode; list?: string };

// Isi bab yang sudah dibangun, per objek section (objek section yang tidak diedit tetap sama di antara ketikan).
// `token` berganti bila gaya/penomoran/referensi berubah sehingga semua entri lama otomatis tidak terpakai.
const FLOW_CACHE = new WeakMap<Section, { token: object; offset: number; node: ReactNode }>();

const PLACEHOLDER = /\{([a-z_]+(?:\.[a-z0-9_]+)*)\}/g;

function lookup(meta: Record<string, unknown>, path: string): string {
  let cur: unknown = meta;
  for (const part of path.split(".")) {
    if (cur == null) return "";
    cur = Array.isArray(cur) ? cur[Number(part)] : (cur as Record<string, unknown>)[part];
  }
  return cur == null ? "" : String(cur);
}

export function DocumentPreview(props: {
  structure: StructureItem[];
  sections: Section[];
  metadata: Metadata;
  rules: Rules;
  style: PreviewStyle;
  numbering: Record<string, NumberEntry>;
  references: Reference[];
  citation: CitationStyle;
  documentId: string;
  outline: OutlineEntry[];
  targets: Target[];
  chapterLabel: Map<string, string>;
  activeId?: string;
  onOpen: (id: string) => void;
}) {
  const sections = useDeferredValue(props.sections);
  const metadata = useDeferredValue(props.metadata);
  const { structure, rules, style, numbering, references, citation, documentId, outline, targets, chapterLabel } = props;
  const [zoom, setZoom] = useState<"fit" | "real">("fit");
  const [boxW, setBoxW] = useState(400);
  const [layouts, setLayouts] = useState<Record<string, Layout>>({});
  const box = useRef<HTMLDivElement>(null);
  const pageW = style.pageWidthMm * PX_PER_MM;
  const scale = zoom === "real" ? 1 : Math.min(1, (boxW - 8) / pageW);
  const line = style.linePt;
  const meta = metadata as Record<string, unknown>;
  const fill = (t: string) => t.replace(PLACEHOLDER, (_, p: string) => lookup(meta, p) || "……");
  const refsMap = useMemo(() => new Map(references.map((r) => [r.id, r])), [references]);
  // Isi tiap bab di-cache per objek section: saat mengetik di satu bab, bab lain tidak dibangun ulang.
  // Cache dibuang bila hal yang memengaruhi semua bab berubah (gaya, nomor, referensi, label bab).
  const chapterKey = JSON.stringify([...chapterLabel]);
  const cacheToken = useMemo(
    () => ({}),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- kunci cache, bukan nilai yang dipakai di dalam
    [style, numbering, refsMap, citation, documentId, structure, chapterKey],
  );
  // Peta node → section untuk daftar tabel/gambar (sekali per perubahan isi, bukan per entri).
  const sectionOfNode = useMemo(() => {
    const m = new Map<string, string>();
    const walk = (nodes: JSONNode[] | undefined, sid: string) => {
      for (const node of nodes ?? []) {
        const id = node.attrs?.id;
        if (typeof id === "string") m.set(id, sid);
        walk(node.content, sid);
      }
    };
    for (const s of sections) walk(s.content.content as JSONNode[] | undefined, s.id);
    return m;
  }, [sections]);

  useLayoutEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setBoxW(el.clientWidth));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const title = (t: string, size = style.chapter.fontPt) => (
    <div style={{ textAlign: "center", fontWeight: 700, fontSize: pt(size), lineHeight: 1.2, paddingBottom: pt(style.chapter.afterLines * line) }}>{t}</div>
  );
  const rows = (items: string[], indentMm: number, lineHeight = 1.2) => (
    <table style={{ marginLeft: `${indentMm}mm`, borderCollapse: "collapse", lineHeight, textAlign: "left" }}>
      <tbody>
        {items.map((r, i) => {
          const [a, b] = r.split("|");
          return <tr key={i}><td style={{ paddingRight: "0.5em", verticalAlign: "top", whiteSpace: "nowrap" }}>{fill(a ?? "")}</td><td style={{ verticalAlign: "top" }}>: {fill(b ?? "")}</td></tr>;
        })}
      </tbody>
    </table>
  );
  const signatures = (items: string[]) => (
    <div style={{ display: "flex", justifyContent: "space-between", gap: "1.5em", lineHeight: 1.2, marginTop: pt(line * 0.5) }}>
      {items.slice(0, 2).map((r, i) => {
        const [role, name, id] = r.split("|");
        return (
          <div key={i} style={{ width: "48%", textAlign: "center" }}>
            <div style={{ whiteSpace: "pre-line" }}>{fill(role ?? "")}</div>
            <div style={{ height: pt(line * 3) }} />
            <div style={{ textDecoration: "underline" }}>{fill(name ?? "")}</div>
            <div>{fill(id ?? "")}</div>
          </div>
        );
      })}
    </div>
  );

  // Daftar bagian halaman otomatis → konten; bagian tulisan → judul + blok (sama seperti editor).
  const items: Item[] = (() => {
    const firstChapter = structure.findIndex((s) => s.render_as === "chapter");
    const out: Item[] = [];
    let footnoteOffset = 0;
    structure.forEach((it, idx) => {
      const front = firstChapter < 0 || idx < firstChapter;
      const p = (it.params ?? {}) as Record<string, unknown>;
      const str = (k: string) => (typeof p[k] === "string" ? (p[k] as string) : "");
      const arr = (k: string) => (Array.isArray(p[k]) ? (p[k] as string[]) : []);
      if (it.kind === "generated") {
        let flow: ReactNode = null;
        let list: string | undefined;
        const src = it.source;
        if (src === "title_page" || src === "cover") {
          const lines = arr("institution_lines");
          flow = (
            <div data-kind="atomic" style={{ textAlign: "center", lineHeight: 1.2, display: "flex", flexDirection: "column", alignItems: "center", gap: pt(line) }}>
              <div style={{ fontWeight: 700, fontSize: pt(16), marginTop: pt(line) }}>{(lookup(meta, "title") || "JUDUL TUGAS AKHIR").toUpperCase()}</div>
              <div style={{ fontWeight: 700, marginTop: pt(line) }}>{str("doc_type")}</div>
              <div style={{ whiteSpace: "pre-line", fontSize: pt(11) }}>{fill(str("purpose"))}</div>
              <div style={{ fontSize: pt(11) }}>{str("by_label")}</div>
              <div style={{ fontWeight: 700 }}><div style={{ textDecoration: "underline" }}>{(lookup(meta, "author") || "NAMA").toUpperCase()}</div><div>{lookup(meta, "student_id")}</div></div>
              <div aria-hidden style={{ width: "3.5cm", height: "3.5cm", borderRadius: "50%", border: "1.5px solid #999", display: "grid", placeItems: "center", color: "#999", fontSize: pt(9), margin: `${pt(line)} 0` }}>logo kampus</div>
              <div style={{ fontWeight: 700, marginTop: pt(line * 2) }}>{lines.map((l, i) => <div key={i}>{fill(l).toUpperCase()}</div>)}</div>
            </div>
          );
        } else if (src === "approval_page") {
          flow = (
            <div data-kind="atomic" style={{ lineHeight: 1.2 }}>
              {title(str("heading"), 16)}
              <div style={{ textAlign: "center", fontWeight: 700, marginBottom: pt(line) }}>{(lookup(meta, "title") || "……").toUpperCase()}</div>
              <div style={{ textAlign: "center", fontWeight: 700, fontStyle: "italic", marginBottom: pt(line) }}>{(lookup(meta, "title_en") || "……").toUpperCase()}</div>
              <div style={{ textAlign: "center", marginBottom: pt(line * 0.5) }}>{str("by_label")}</div>
              {rows(arr("identity"), 35)}
              <div style={{ textAlign: "center", marginTop: pt(line) }}>{str("approve_label")}</div>
              {signatures(arr("signatures_1"))}
              <div style={{ textAlign: "center", marginTop: pt(line) }}>{str("acknowledge_label")}</div>
              {signatures(arr("signatures_2"))}
              <div style={{ textAlign: "center", marginTop: pt(line * 1.5) }}>{arr("footer").map((l, i) => <div key={i}>{fill(l)}</div>)}</div>
            </div>
          );
        } else if (src === "statement") {
          const compact = !!str("compact");
          flow = (
            <div data-kind="atomic" style={{ lineHeight: str("line_spacing") ? 1.2 : style.lineSpacing * 1.2, fontSize: compact ? pt(style.fontPt - 1) : undefined, textAlign: style.align }}>
              {title(it.title ?? "", 14)}
              <p style={{ margin: 0 }}>{str("intro")}</p>
              {rows(arr("identity"), style.indentMm, str("identity_line_spacing") === "body" ? style.lineSpacing * 1.2 : Number(str("identity_line_spacing") || 1) * 1.2)}
              {arr("paragraphs").map((x, i) => <p key={i} style={{ margin: `${pt(line * Number(str("paragraph_gap") || 1))} 0 0` }}>{fill(x)}</p>)}
              <div style={{ marginLeft: "55%", marginTop: pt(line * 1.5), lineHeight: 1.2, textAlign: "left" }}>
                <div>{fill(str("place_date"))}</div><div>{str("closing_label")}</div>
                <div style={{ height: pt(line * 2.5) }} /><div style={{ textDecoration: "underline" }}>{fill(str("signer_name"))}</div><div>{fill(str("signer_id"))}</div>
              </div>
              {arr("signatures").length > 0 && <><div style={{ textAlign: "center", marginTop: pt(line) }}>{str("acknowledge_label")}</div>{signatures(arr("signatures"))}</>}
              {str("note") && <div style={{ fontSize: pt(9), marginTop: pt(line) }}>{str("note")}</div>}
            </div>
          );
        } else if (src === "toc" || src === "list_of_tables" || src === "list_of_figures" || src === "list_of_appendices" || src === "bibliography") {
          list = src;
        }
        out.push({ key: `g:${it.key}`, openId: `generated:${it.key}`, front, hidePage: !!it.hide_page_number, flow, list });
        return;
      }
      for (const sec of sections.filter((s) => s.section_key === it.key)) {
        const cached = FLOW_CACHE.get(sec);
        if (cached && cached.token === cacheToken && cached.offset === footnoteOffset) {
          out.push({ key: `s:${sec.id}`, openId: sec.id, front, hidePage: false, flow: cached.node });
          footnoteOffset += countFootnotes(sec.content.content as JSONNode[] | undefined);
          continue;
        }
        const ctx: Ctx = { s: style, numbering, refs: refsMap, cite: citation, documentId, footnotes: Array.from({ length: footnoteOffset }, () => 0) };
        const t = (it.title_locked ? it.title : sec.title || it.title) ?? "";
        const blocks = (sec.content.content ?? []) as JSONNode[];
        let head: ReactNode;
        if (it.render_as === "chapter") {
          head = (
            <div data-kind="atomic" style={{ textAlign: style.chapter.align, fontWeight: 700, fontSize: pt(style.chapter.fontPt), lineHeight: 1.2, paddingBottom: pt(style.chapter.afterLines * line) }}>
              <div>{chapterLabel.get(sec.id)}</div><div>{style.chapter.uppercase ? t.toUpperCase() : t}</div>
            </div>
          );
        } else if (it.render_as === "appendix") {
          head = <div data-kind="atomic" style={{ fontWeight: 700, paddingBottom: pt(line) }}>{numbering[sec.id]?.label ?? "Lampiran"}. {t}</div>;
        } else {
          head = <div data-kind="atomic">{title(t.toUpperCase())}</div>;
        }
        const node = (
          <>
            {head}
            {blocks.map((n, i) => (
              <div key={String(n.attrs?.id ?? i)} data-kind={kindOf(n.type)} data-anchor={["heading", "table", "figure"].includes(n.type) ? String(n.attrs?.id) : undefined} style={{ display: "flow-root" }}>
                {block(n, ctx, i === 0 || blocks[i - 1]?.type === "heading", it.render_as === "abstract")}
              </div>
            ))}
          </>
        );
        FLOW_CACHE.set(sec, { token: cacheToken, offset: footnoteOffset, node });
        footnoteOffset = ctx.footnotes.length;
        out.push({ key: `s:${sec.id}`, openId: sec.id, front, hidePage: false, flow: node });
      }
    });
    return out;
  })();

  // Nomor halaman global
  const starts: Record<string, number> = {};
  let n = 0;
  for (const it of items) { starts[it.key] = n; n += layouts[it.key]?.pages ?? 1; }
  const mainStart = items.find((it) => !it.front);
  const mainIdx = mainStart ? starts[mainStart.key] : Infinity;
  const label = (idx: number) => pageLabel(idx, mainIdx);
  const pageOfKey = (key: string, anchor?: string) => {
    if (starts[key] === undefined) return "";
    return label(starts[key] + (anchor ? (layouts[key]?.anchors[anchor] ?? 0) : 0));
  };
  const keyOfSection = (id: string) => (id.startsWith("generated:") ? `g:${id.slice(10)}` : `s:${id}`);
  // Halaman daftar butuh nomor halaman (`pageOfKey`), jadi baru dibangun di sini, bukan saat menyusun `items`.
  for (const it of items) if (it.list) it.flow = listFlow(it.list);

  function listFlow(kind: string): ReactNode {
    const entryStyle: CSSProperties = { display: "flex", gap: "0.4em", alignItems: "baseline", lineHeight: 1.25, textAlign: "left" };
    const dots = <span style={{ flex: 1, borderBottom: "1px dotted #555", transform: "translateY(-0.25em)" }} />;
    const titleText = kind === "toc" ? rules["lists.toc_title"]?.value : kind === "list_of_tables" ? rules["lists.lot_title"]?.value
      : kind === "list_of_figures" ? rules["lists.lof_title"]?.value : kind === "list_of_appendices" ? rules["lists.lol_title"]?.value : rules["bibliography.title"]?.value;
    const head = <div data-kind="atomic">{title(String(titleText ?? ""))}</div>;
    if (kind === "bibliography") {
      const cited = new Set<string>();
      for (const s of sections) walkCites(s.content.content as JSONNode[] | undefined, cited);
      const refs = references.filter((r) => cited.has(r.id)).map(formatReferenceLine).sort((a, b) => a.localeCompare(b, "id"));
      return (
        <>
          {head}
          {refs.length === 0 && <div data-kind="text" style={{ color: "#888", fontStyle: "italic" }}>Belum ada referensi yang dikutip.</div>}
          {refs.map((r, i) => (
            <div key={i} data-kind="text" style={{ paddingLeft: "1.25cm", textIndent: "-1.25cm", lineHeight: 1.2, marginBottom: pt(line * 0.6), textAlign: "justify" }}>{r}</div>
          ))}
        </>
      );
    }
    let entries: { text: string; page: string; level: number; bold?: boolean }[] = [];
    if (kind === "toc") {
      entries = outline.map((e) => ({
        text: [e.number && e.level > 0 ? `${e.number}.` : e.number, e.text].filter(Boolean).join(e.level === 0 ? " " : "  "),
        page: pageOfKey(keyOfSection(e.sectionId), e.nodeId),
        level: e.level,
        bold: e.level === 0,
      }));
    } else if (kind === "list_of_appendices") {
      entries = sections.filter((s) => structure.find((x) => x.key === s.section_key)?.render_as === "appendix")
        .map((s) => ({ text: `${numbering[s.id]?.label ?? "Lampiran"}. ${s.title ?? ""}`, page: pageOfKey(`s:${s.id}`), level: 0 }));
    } else {
      const want = kind === "list_of_tables" ? "table" : "figure";
      entries = targets.filter((t) => t.kind === want).map((t) => {
        const sid = sectionOfNode.get(t.id);
        return { text: `${t.label}. ${t.text}`, page: sid ? pageOfKey(`s:${sid}`, t.id) : "", level: 0 };
      });
    }
    return (
      <>
        {head}
        <div data-kind="atomic" style={{ textAlign: "right", fontStyle: "italic", marginBottom: pt(line * 0.5) }}>Halaman</div>
        {entries.map((e, i) => (
          <div key={i} data-kind="text" style={{ ...entryStyle, paddingLeft: `${e.level * 1}cm`, fontWeight: e.bold ? 700 : 400, marginTop: e.bold && i > 0 ? pt(line * 0.5) : 0 }}>
            <span>{e.text}</span>{dots}<span>{e.page}</span>
          </div>
        ))}
      </>
    );
  }

  // Gulir ke bagian yang sedang dibuka di editor
  useEffect(() => {
    if (!props.activeId) return;
    document.getElementById(`pv-${keyOfSection(props.activeId)}`)?.scrollIntoView({ block: "start", behavior: "smooth" });
  }, [props.activeId]);

  const total = n;
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted">{total} halaman · seluruh dokumen · klik halaman untuk membuka bagiannya</p>
        <div role="group" aria-label="Zoom preview" className="inline-flex rounded-full border border-border bg-surface p-0.5 text-xs">
          {([["fit", "Pas lebar"], ["real", "100%"]] as const).map(([id, lbl]) => (
            <button key={id} type="button" aria-pressed={zoom === id} onClick={() => setZoom(id)} className={`rounded-md px-2.5 py-0.5 transition-colors ${zoom === id ? "bg-surface font-medium text-foreground shadow-card" : "text-muted hover:text-foreground"}`}>{lbl}</button>
          ))}
        </div>
      </div>
      <div ref={box} role="region" aria-label="Preview halaman" className="overflow-x-auto rounded-lg bg-desk-deep p-1">
        <div style={{ zoom: scale, width: pageW }} className="mx-auto space-y-3 py-1">
          {items.map((it) => (
            <PagedItem
              key={it.key}
              item={it}
              style={style}
              startIndex={starts[it.key]}
              mainIdx={mainIdx}
              position={(it.front ? rules["pagination.front_matter_position"]?.value : rules["pagination.main_matter_position"]?.value) as string | undefined}
              onLayout={(l) => setLayouts((cur) => (sameLayout(cur[it.key], l) ? cur : { ...cur, [it.key]: l }))}
              onOpen={() => props.onOpen(it.openId)}
            />
          ))}
        </div>
      </div>
    </div>
  );
}

function walkCites(nodes: JSONNode[] | undefined, out: Set<string>) {
  for (const n of nodes ?? []) {
    if (n.type === "citation") for (const id of (n.attrs?.reference_ids as string[] | undefined) ?? []) out.add(id);
    walkCites(n.content, out);
  }
}

const sameLayout = (a: Layout | undefined, b: Layout) =>
  !!a && a.pages === b.pages && JSON.stringify(a.anchors) === JSON.stringify(b.anchors);

const pageLabel = (idx: number, mainIdx: number) => (idx < mainIdx ? roman(idx + 1).toLowerCase() : String(idx - mainIdx + 1));

function countFootnotes(nodes: JSONNode[] | undefined): number {
  let n = 0;
  for (const node of nodes ?? []) n += (node.type === "footnote" ? 1 : 0) + countFootnotes(node.content);
  return n;
}

type PagedProps = {
  item: Item; style: PreviewStyle; startIndex: number; mainIdx: number; position?: string;
  onLayout: (l: Layout) => void; onOpen: () => void;
};

/** Satu bagian dokumen: diukur tersembunyi, lalu dipotong menjadi lembar-lembar A4.
 *  Hanya digambar ulang bila isinya atau penomorannya berubah (fungsi callback dibaca lewat ref). */
const PagedItem = memo(PagedItemInner, (a, b) =>
  a.item.flow === b.item.flow && a.item.key === b.item.key && a.item.hidePage === b.item.hidePage &&
  a.style === b.style && a.startIndex === b.startIndex && a.mainIdx === b.mainIdx && a.position === b.position);

function PagedItemInner({ item, style, startIndex, mainIdx, position, onLayout, onOpen }: PagedProps) {
  const label = (i: number) => pageLabel(i, mainIdx);
  const open = useRef(onOpen);
  useEffect(() => { open.current = onOpen; });
  const flowRef = useRef<HTMLDivElement>(null);
  const [breaks, setBreaks] = useState<number[]>([0]);
  const { margin: m } = style;
  const pageW = style.pageWidthMm * PX_PER_MM;
  const pageH = style.pageHeightMm * PX_PER_MM;
  const contentW = (style.pageWidthMm - m.left - m.right) * PX_PER_MM;
  const contentH = (style.pageHeightMm - m.top - m.bottom) * PX_PER_MM;
  const lineH = style.fontPt * 1.2 * style.lineSpacing * (96 / 72);
  const report = useRef(onLayout);
  useEffect(() => { report.current = onLayout; });

  useLayoutEffect(() => {
    const el = flowRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => {
      const kids = Array.from(el.children) as HTMLElement[];
      const blocks: FlowBlock[] = kids.map((k) => ({ top: k.offsetTop, height: k.offsetHeight, kind: (k.dataset.kind ?? "text") as FlowBlock["kind"] }));
      const b = pageBreaks(blocks, contentH, lineH);
      setBreaks(b);
      const anchors: Record<string, number> = {};
      for (const k of kids) {
        const a = k.dataset.anchor;
        if (a) anchors[a] = Math.max(0, b.filter((x) => x <= k.offsetTop + 1).length - 1);
      }
      report.current({ pages: b.length, anchors });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [contentH, lineH]);

  const flowStyle: CSSProperties = {
    width: contentW, fontFamily: style.fontFamily, fontSize: pt(style.fontPt), lineHeight: style.lineSpacing * 1.2,
    textAlign: style.align, color: "#111", display: "flow-root",
  };
  const align = position === "bottom_right" ? "right" : position === "top_right" ? "right" : "center";
  return (
    <div id={`pv-${item.key}`}>
      <div aria-hidden style={{ position: "absolute", visibility: "hidden", pointerEvents: "none", left: -10000, top: 0 }}>
        <div ref={flowRef} style={{ ...flowStyle, position: "relative" }}>{item.flow}</div>
      </div>
      {breaks.map((start, i) => {
        const end = breaks[i + 1];
        const h = end !== undefined ? end - start : contentH;
        return (
          <Fragment key={i}>
            <div
              role="button"
              tabIndex={0}
              title="Klik untuk membuka bagian ini di editor"
              aria-label={`Halaman ${item.hidePage ? "" : label(startIndex + i)}: klik untuk membuka bagian ini di editor`.replace("  ", " ")}
              onClick={() => open.current()}
              onKeyDown={(e) => e.key === "Enter" && open.current()}
              className="light-scope relative mb-3 cursor-pointer bg-white shadow-[0_1px_3px_rgb(0_0_0/0.25)] outline-offset-2 hover:outline hover:outline-2 hover:outline-[#2a3bdb]"
              style={{ width: pageW, height: pageH, padding: `${m.top}mm ${m.right}mm ${m.bottom}mm ${m.left}mm` }}
            >
              <NearViewport style={{ height: Math.min(h, contentH), overflow: "hidden" }}>
                <div aria-hidden={i > 0} style={{ ...flowStyle, transform: `translateY(${-start}px)` }}>{item.flow}</div>
              </NearViewport>
              {!item.hidePage && (
                <span className="absolute text-black/60" style={{ bottom: `${Math.max(m.bottom - 10, 8)}mm`, left: `${m.left}mm`, right: `${m.right}mm`, textAlign: align, fontFamily: style.fontFamily, fontSize: pt(style.fontPt) }}>
                  {label(startIndex + i)}
                </span>
              )}
            </div>
          </Fragment>
        );
      })}
    </div>
  );
}

/** Isi halaman hanya digambar bila halaman dekat layar; halaman jauh tetap kosong berukuran sama.
 *  Dokumen 80 halaman tidak lagi menggambar 80 salinan isi setiap kali mengetik. */
function NearViewport({ style, children }: { style: CSSProperties; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  const [near, setNear] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof IntersectionObserver === "undefined") {
      setNear(true);
      return;
    }
    const io = new IntersectionObserver(([e]) => setNear(e.isIntersecting), { rootMargin: "1500px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return <div ref={ref} style={style}>{near ? children : null}</div>;
}
