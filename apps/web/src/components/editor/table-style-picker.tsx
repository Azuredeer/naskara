"use client";

// Pilihan gaya garis tabel bergambar: setiap pilihan menggambar tabel mini 3x3 dengan garis yang benar-benar dicetak.
import { TABLE_BORDER_STYLES, type TableBorderStyle } from "@/lib/editor/table-style";

const W = 48;
const H = 30;
const ROW = H / 3;

function lines(style: TableBorderStyle): { h: number[]; v: boolean } {
  switch (style) {
    case "grid": return { h: [0, 1, 2, 3], v: true };
    case "rows": return { h: [0, 1, 2, 3], v: false };
    case "header_box": return { h: [0, 1], v: false };
    case "header_line": return { h: [1], v: false };
    case "none": return { h: [], v: false };
    default: return { h: [0, 1, 3], v: false };
  }
}

export function TableStyleThumb({ style }: { style: TableBorderStyle }) {
  const { h, v } = lines(style);
  return (
    <svg viewBox={`-1 -1 ${W + 2} ${H + 2}`} width={W + 2} height={H + 2} aria-hidden className="shrink-0">
      {/* isi sel: garis tipis abu sebagai teks */}
      {[0, 1, 2].map((r) => [0, 1, 2].map((c) => (
        <rect key={`${r}${c}`} x={c * 16 + 3} y={r * ROW + 4} width={r === 0 ? 8 : 10} height={2} rx={1}
          className={r === 0 ? "fill-foreground/70" : "fill-foreground/25"} />
      )))}
      {h.map((i) => <line key={i} x1={0} x2={W} y1={i * ROW} y2={i * ROW} className="stroke-foreground" strokeWidth={1} />)}
      {v && [0, 16, 32, 48].map((x) => <line key={x} x1={x} x2={x} y1={0} y2={H} className="stroke-foreground" strokeWidth={1} />)}
    </svg>
  );
}

export function TableStylePicker({ value, onChange }: { value: TableBorderStyle; onChange: (s: TableBorderStyle) => void }) {
  return (
    <div role="radiogroup" aria-label="Gaya garis tabel" className="grid grid-cols-2 gap-2 sm:grid-cols-3">
      {TABLE_BORDER_STYLES.map((s) => (
        <button key={s.id} type="button" role="radio" aria-checked={value === s.id} title={s.hint} onClick={() => onChange(s.id)}
          className={`flex flex-col items-start gap-2 rounded-lg border p-3 text-left transition-colors ${value === s.id ? "border-accent bg-accent-soft" : "border-border hover:border-foreground/40"}`}>
          <TableStyleThumb style={s.id} />
          <span className="text-sm font-medium leading-tight">{s.label}</span>
        </button>
      ))}
    </div>
  );
}
