"use client";

import type { Editor } from "@tiptap/react";
import { useEditorState } from "@tiptap/react";
import { useState, type ReactNode } from "react";
import { Button, Dialog, Field, inputBase, inputClass } from "../ui";
import { useAcademic } from "./academic-context";
import { AssetPicker } from "./asset-picker";

const HEADING_LABEL: Record<number, string> = { 1: "Subjudul (1.1)", 2: "Sub-subjudul (1.1.1)", 3: "Tingkat 3 (1.1.1.1)" };

function Tool({ active, disabled, onClick, label, children }: { active?: boolean; disabled?: boolean; onClick: () => void; label: string; children: ReactNode }) {
  return (
    <button
      type="button"
      title={label}
      aria-label={label}
      aria-pressed={active}
      disabled={disabled}
      onMouseDown={(e) => e.preventDefault()} // jangan ambil fokus dari editor
      onClick={onClick}
      className={`min-w-8 rounded px-2 py-1 text-sm disabled:opacity-40 ${active ? "bg-accent/15 text-accent" : "hover:bg-background"}`}
    >
      {children}
    </button>
  );
}

const Sep = () => <span className="mx-1 h-5 w-px bg-border" aria-hidden />;

export function Toolbar({ editor, maxHeadingLevel }: { editor: Editor; maxHeadingLevel: number }) {
  const s = useEditorState({
    editor,
    selector: ({ editor: e }) => ({
      bold: e.isActive("bold"),
      italic: e.isActive("italic"),
      underline: e.isActive("underline"),
      sup: e.isActive("superscript"),
      sub: e.isActive("subscript"),
      bullet: e.isActive("bulletList"),
      ordered: e.isActive("orderedList"),
      quote: e.isActive("blockquote"),
      inTable: e.isActive("table"),
      level: ([1, 2, 3] as const).find((l) => e.isActive("heading", { level: l })) ?? 0,
      canUndo: e.can().undo(),
      canRedo: e.can().redo(),
      table: e.getAttributes("table") as { caption?: string; note?: string | null; numbered?: boolean },
    }),
  });
  const [tableDialog, setTableDialog] = useState(false);
  const [imageDialog, setImageDialog] = useState(false);
  const academic = useAcademic();
  const c = () => editor.chain().focus();

  return (
    <div className="sticky top-0 z-10 border-b border-border bg-surface/95 backdrop-blur">
      <div className="flex flex-wrap items-center gap-0.5 px-2 py-1.5">
        <select
          aria-label="Jenis paragraf"
          className={`${inputBase} py-1`}
          value={s.level}
          onChange={(e) => {
            const level = Number(e.target.value);
            if (level === 0) c().setParagraph().run();
            else c().setHeading({ level: level as 1 | 2 | 3 }).run();
          }}
        >
          <option value={0}>Paragraf</option>
          {[1, 2, 3].filter((l) => l <= maxHeadingLevel).map((l) => (
            <option key={l} value={l}>{HEADING_LABEL[l]}</option>
          ))}
        </select>
        <Sep />
        <Tool label="Tebal" active={s.bold} onClick={() => c().toggleBold().run()}><b>B</b></Tool>
        <Tool label="Miring" active={s.italic} onClick={() => c().toggleItalic().run()}><i>I</i></Tool>
        <Tool label="Garis bawah" active={s.underline} onClick={() => c().toggleUnderline().run()}><u>U</u></Tool>
        <Tool label="Superskrip" active={s.sup} onClick={() => c().toggleSuperscript().run()}>x²</Tool>
        <Tool label="Subskrip" active={s.sub} onClick={() => c().toggleSubscript().run()}>x₂</Tool>
        <Sep />
        <Tool label="Daftar berbutir" active={s.bullet} onClick={() => c().toggleBulletList().run()}>• Daftar</Tool>
        <Tool label="Daftar bernomor" active={s.ordered} onClick={() => c().toggleOrderedList().run()}>1. Daftar</Tool>
        <Tool label="Kutipan panjang" active={s.quote} onClick={() => c().toggleBlockquote().run()}>❝ Kutipan</Tool>
        <Sep />
        <Tool label="Sisipkan tabel" onClick={() => setTableDialog(true)}>▦ Tabel</Tool>
        <Tool label="Sisipkan gambar" onClick={() => setImageDialog(true)}>🖼 Gambar</Tool>
        <Tool label="Halaman baru" onClick={() => c().insertContent({ type: "pageBreak" }).run()}>⤓ Halaman baru</Tool>
        <Sep />
        <Tool label="Sisipkan persamaan" onClick={() => c().insertContent({ type: "equationBlock", attrs: { latex_math: "" } }).run()}>∑ Persamaan</Tool>
        <Tool label="Sisipkan sitasi" onClick={() => academic.openCitation()}>❞ Sitasi</Tool>
        <Tool label="Sisipkan referensi silang" onClick={() => academic.openCrossRef()}>↗ Ref. silang</Tool>
        <Tool label="Sisipkan catatan kaki" onClick={() => academic.openFootnote()}>¹ Catatan kaki</Tool>
        <Sep />
        <Tool label="Batalkan" disabled={!s.canUndo} onClick={() => c().undo().run()}>↶</Tool>
        <Tool label="Ulangi" disabled={!s.canRedo} onClick={() => c().redo().run()}>↷</Tool>
      </div>
      {s.inTable && (
        <div className="flex flex-wrap items-center gap-2 border-t border-border bg-background px-3 py-1.5 text-sm">
          <span className="font-medium">Tabel:</span>
          <label className="flex items-center gap-1 text-xs">
            <input
              type="checkbox"
              aria-label="Tabel tanpa nomor"
              checked={s.table.numbered === false}
              onChange={(e) => editor.commands.updateAttributes("table", { numbered: e.target.checked ? false : true })}
            />
            Tanpa nomor (biodata)
          </label>
          <input
            aria-label="Judul tabel"
            disabled={s.table.numbered === false}
            className={`${inputBase} w-72 py-1 ${s.table.caption?.trim() || s.table.numbered === false ? "" : "border-danger"}`}
            placeholder="Judul tabel (wajib)"
            value={s.table.caption ?? ""}
            onChange={(e) => editor.commands.updateAttributes("table", { caption: e.target.value })}
          />
          <input
            aria-label="Catatan tabel"
            className={`${inputBase} w-56 py-1`}
            placeholder="Sumber/keterangan (opsional)"
            value={s.table.note ?? ""}
            onChange={(e) => editor.commands.updateAttributes("table", { note: e.target.value || null })}
          />
          <Button size="sm" onClick={() => c().addRowAfter().run()}>+ Baris</Button>
          <Button size="sm" onClick={() => c().addColumnAfter().run()}>+ Kolom</Button>
          <Button size="sm" onClick={() => c().deleteRow().run()}>− Baris</Button>
          <Button size="sm" onClick={() => c().deleteColumn().run()}>− Kolom</Button>
          <Button size="sm" onClick={() => c().toggleHeaderRow().run()}>Baris judul kolom</Button>
          <Button size="sm" variant="danger" onClick={() => c().deleteTable().run()}>Hapus tabel</Button>
        </div>
      )}
      <InsertTableDialog
        open={tableDialog}
        onClose={() => setTableDialog(false)}
        onInsert={(caption, rows, cols) => {
          setTableDialog(false);
          c().insertTable({ rows, cols, withHeaderRow: true }).updateAttributes("table", { caption }).run();
        }}
      />
      <AssetPicker
        open={imageDialog}
        onClose={() => setImageDialog(false)}
        onInsert={(assetId, caption) => {
          setImageDialog(false);
          c().insertContent({ type: "figure", attrs: { asset_id: assetId, caption } }).run();
        }}
      />
    </div>
  );
}

function InsertTableDialog({ open, onClose, onInsert }: { open: boolean; onClose: () => void; onInsert: (caption: string, rows: number, cols: number) => void }) {
  const [caption, setCaption] = useState("");
  const [rows, setRows] = useState(3);
  const [cols, setCols] = useState(3);
  return (
    <Dialog open={open} onClose={onClose} title="Sisipkan tabel">
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          onInsert(caption.trim(), rows, cols);
          setCaption("");
        }}
      >
        <Field label="Judul tabel" hint="wajib, tanpa titik di akhir">
          <input required className={inputClass} value={caption} onChange={(e) => setCaption(e.target.value)} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Baris (termasuk judul kolom)"><input type="number" min={2} max={100} className={inputClass} value={rows} onChange={(e) => setRows(Number(e.target.value))} /></Field>
          <Field label="Kolom"><input type="number" min={1} max={30} className={inputClass} value={cols} onChange={(e) => setCols(Number(e.target.value))} /></Field>
        </div>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={!caption.trim()}>Sisipkan</Button>
        </div>
      </form>
    </Dialog>
  );
}
