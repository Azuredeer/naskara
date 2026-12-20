// Gaya garis tabel. Nilai yang sama dipakai schema dokumen (table.attrs.border_style), editor, preview, dan
// renderer PDF (services/renderer/uskrender/generator.py). Default "three_line" = tampilan PDF selama ini.

export type TableBorderStyle = "three_line" | "grid" | "rows" | "header_line" | "header_box" | "none";

export const TABLE_BORDER_STYLES: { id: TableBorderStyle; label: string; hint: string }[] = [
  { id: "three_line", label: "Tiga garis", hint: "Garis atas, bawah judul kolom, dan bawah (umum di karya ilmiah)" },
  { id: "grid", label: "Semua garis", hint: "Kotak penuh: garis di setiap baris dan kolom" },
  { id: "rows", label: "Garis tiap baris", hint: "Garis mendatar di setiap baris, tanpa garis tegak" },
  { id: "header_box", label: "Garis judul kolom", hint: "Garis di atas dan di bawah judul kolom saja, tanpa garis penutup" },
  { id: "header_line", label: "Satu garis", hint: "Hanya satu garis di bawah judul kolom" },
  { id: "none", label: "Tanpa garis", hint: "Tanpa garis sama sekali (mis. biodata)" },
];

export function borderStyleOf(attrs: Record<string, unknown> | undefined): TableBorderStyle {
  const v = attrs?.border_style;
  return TABLE_BORDER_STYLES.some((s) => s.id === v) ? (v as TableBorderStyle) : "three_line";
}

const LINE = "0.75pt solid #222";

/**
 * Garis satu sel untuk preview. `row` dihitung dari 0; `headRows` = jumlah baris judul kolom di awal tabel.
 * Tiga garis/satu garis tanpa baris judul: garis "bawah judul" ditaruh di bawah baris pertama (sama seperti PDF).
 */
export function cellBorder(style: TableBorderStyle, row: number, rows: number, headRows: number): Record<string, string> {
  const last = row === rows - 1;
  const headEnd = (headRows || 1) - 1;
  switch (style) {
    case "grid":
      return { border: LINE };
    case "rows":
      return { borderTop: row === 0 ? LINE : "none", borderBottom: LINE };
    case "header_line":
      return { borderBottom: row === headEnd && !last ? LINE : "none" };
    case "header_box":
      return { borderTop: row === 0 ? LINE : "none", borderBottom: row === headEnd && !last ? LINE : "none" };
    case "none":
      return {};
    default:
      return {
        borderTop: row === 0 ? LINE : "none",
        borderBottom: last || (row === headEnd && headRows > 0) ? LINE : "none",
      };
  }
}
