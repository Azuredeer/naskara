"use client";

import { NodeViewWrapper, type ReactNodeViewProps } from "@tiptap/react";
import { useAcademic } from "./academic-context";
import { assetUrl, useDocumentId } from "./document-context";

/** Tampilan node gambar: pratinjau, judul (wajib) dan lebar dapat diubah langsung. */
export function FigureView({ node, updateAttributes, selected }: ReactNodeViewProps) {
  const documentId = useDocumentId();
  const caption = String(node.attrs.caption ?? "");
  const ratio = typeof node.attrs.width_ratio === "number" ? node.attrs.width_ratio : 0.8;
  const { numbering } = useAcademic();
  const num = numbering[String(node.attrs.id)];
  return (
    <NodeViewWrapper as="figure" className={`figure-node ${selected ? "is-selected" : ""}`} data-drag-handle>
      {/* eslint-disable-next-line @next/next/no-img-element -- gambar privat dari API, bukan aset statis */}
      <img src={assetUrl(documentId, String(node.attrs.asset_id))} alt={caption || "Gambar"} style={{ width: `${ratio * 100}%` }} draggable={false} />
      <figcaption contentEditable={false} className="mt-2 flex flex-wrap items-center justify-center gap-2 text-sm">
        <span className="text-muted">{num ? `${num.label}.` : "Gambar …"}</span>
        <input
          aria-label="Judul gambar"
          className={`min-w-64 flex-1 rounded border px-2 py-1 text-center ${caption.trim() ? "border-border" : "border-danger bg-danger/5"}`}
          placeholder="Judul gambar (wajib)"
          value={caption}
          onChange={(e) => updateAttributes({ caption: e.target.value })}
        />
        <label className="flex items-center gap-1 text-xs text-muted">
          Lebar
          <input
            type="range"
            min={10}
            max={100}
            step={5}
            value={Math.round(ratio * 100)}
            onChange={(e) => updateAttributes({ width_ratio: Number(e.target.value) / 100 })}
          />
          {Math.round(ratio * 100)}%
        </label>
      </figcaption>
    </NodeViewWrapper>
  );
}
