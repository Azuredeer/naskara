// Progres kelengkapan dokumen — sama dengan uskcore.document.document_progress (server) agar angka di editor
// dan di kartu dashboard identik. Fungsi murni (diuji Vitest).
import type { StructureItem } from "../types";
import { metaFilled } from "./section-guide";

type Node = { type: string; content?: Node[]; text?: string };
type Sec = { section_key: string; content: { content?: Node[] } };

export type Progress = { sections_written: number; sections_total: number; data_filled: number; data_total: number; percent: number };

const text = (nodes: Node[] | undefined): string => (nodes ?? []).map((n) => (n.type === "text" ? (n.text ?? "") : text(n.content))).join("");

function walk(nodes: Node[] | undefined, fn: (n: Node) => void) {
  for (const n of nodes ?? []) {
    fn(n);
    walk(n.content, fn);
  }
}

export function hasWriting(blocks: Node[] | undefined): boolean {
  let found = false;
  walk(blocks, (n) => {
    if (["table", "figure", "equation"].includes(n.type) || (n.type === "paragraph" && text(n.content).trim())) found = true;
  });
  return found;
}

export function documentProgress(structure: StructureItem[], sections: Sec[], metadata: Record<string, unknown>): Progress {
  const byKey = new Map(structure.map((s) => [s.key, s]));
  const editable = sections.filter((s) => byKey.get(s.section_key)?.kind === "editable");
  const present = new Set(editable.map((s) => s.section_key));
  const missingRequired = structure.filter((s) => s.kind === "editable" && (s.required || Number(s.min ?? 0) > 0) && !present.has(s.key));
  const written = editable.filter((s) => hasWriting(s.content.content)).length;
  const total = editable.length + missingRequired.length;
  const paths = [...new Set(structure.filter((s) => s.kind === "generated" || present.has(s.key)).flatMap((s) => (s.requires_metadata as string[] | undefined) ?? []))];
  const filled = paths.filter((p) => metaFilled(metadata, p)).length;
  const denom = total + paths.length;
  return { sections_written: written, sections_total: total, data_filled: filled, data_total: paths.length, percent: denom ? Math.round((100 * (written + filled)) / denom) : 0 };
}
