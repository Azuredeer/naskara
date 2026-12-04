"use client";

import { createContext, use } from "react";
import type { CitationStyle, Reference } from "@/lib/editor/citation-format";

export type NumberEntry = { kind: string; number: string; label: string };

export type Academic = {
  references: Reference[];
  reloadReferences: () => void;
  numbering: Record<string, NumberEntry>;
  style: CitationStyle;
  equationNumberRequired: boolean;
  /** Perataan persamaan menurut template (equation.alignment) dan indentasinya dalam cm. */
  equationAlign: { left: boolean; indentCm: number };
  /** Buka dialog dari node view (mis. ubah sitasi yang sudah ada). */
  openCitation: (edit?: { pos: number; attrs: Record<string, unknown> }) => void;
  openCrossRef: () => void;
  openFootnote: (edit?: { pos: number; text: string }) => void;
};

export const AcademicContext = createContext<Academic | null>(null);

export function useAcademic(): Academic {
  const v = use(AcademicContext);
  if (!v) throw new Error("useAcademic harus di dalam AcademicContext");
  return v;
}
