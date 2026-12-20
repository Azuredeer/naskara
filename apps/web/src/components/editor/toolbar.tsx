"use client";

import type { Editor } from "@tiptap/react";
import { useEditorState } from "@tiptap/react";
import {
  Asterisk, Bold, Image as ImageIcon, Italic, Link2, List, ListOrdered, Quote, Redo2, SeparatorHorizontal, Sigma,
  Subscript, Superscript, Table, TextQuote, Underline, Undo2, type LucideIcon,
} from "lucide-react";
import { ChevronDown, Plus } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Button, Dialog, Field, inputBase, inputClass } from "../ui";
import { useAcademic } from "./academic-context";
import { AssetPicker } from "./asset-picker";
import { TABLE_BORDER_STYLES, type TableBorderStyle } from "@/lib/editor/table-style";
import { TableStylePicker } from "./table-style-picker";

const HEADING_LABEL: Record<number, string> = { 1: "Subjudul (1.1)", 2: "Sub-subjudul (1.1.1)", 3: "Tingkat 3 (1.1.1.1)" };

/** Tombol toolbar: ikon + (opsional) teks; nama untuk pembaca layar = label; tooltip menyebut pintasan. */
function Tool({ active, disabled, onClick, label, icon: Icon, text, shortcut }: {
  active?: boolean; disabled?: boolean; onClick: () => void; label: string; icon: LucideIcon; text?: string; shortcut?: string;
}) {
  return (
    <button
      type="button"
      title={shortcut ? `${label} (${shortcut})` : label}
      aria-label={label}
      aria-pressed={active}
      disabled={disabled}
      onMouseDown={(e) => e.preventDefault()} // jangan ambil fokus dari editor
      onClick={onClick}
      className={`inline-flex h-8 min-w-8 items-center justify-center gap-1.5 rounded-md px-2 text-[13px] font-medium transition-colors disabled:opacity-35 ${active ? "bg-accent-soft text-accent" : "text-foreground/80 hover:bg-subtle hover:text-foreground"}`}
    >
      <Icon aria-hidden className="size-4" strokeWidth={2} />
      {text && <span className="hidden xl:inline">{text}</span>}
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
      table: e.getAttributes("table") as { caption?: string; note?: string | null; numbered?: boolean; width_ratio?: number; border_style?: string },
    }),
  });
  const [tableDialog, setTableDialog] = useState(false);
  const [imageDialog, setImageDialog] = useState(false);
  const academic = useAcademic();
  const c = () => editor.chain().focus();

  return (
    <div data-tour="toolbar" className="sticky top-0 z-10 -mx-4 border-b border-border bg-surface px-2 sm:-mx-8">
      <div className="flex items-center gap-0.5 overflow-x-auto py-1.5 [scrollbar-width:thin]">
        <select
          aria-label="Jenis paragraf"
          className={`${inputBase} h-8 min-h-8 py-0 text-[13px] font-medium`}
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
        <Tool label="Tebal" icon={Bold} shortcut="Ctrl+B" active={s.bold} onClick={() => c().toggleBold().run()} />
        <Tool label="Miring" icon={Italic} shortcut="Ctrl+I" active={s.italic} onClick={() => c().toggleItalic().run()} />
        <Tool label="Garis bawah" icon={Underline} shortcut="Ctrl+U" active={s.underline} onClick={() => c().toggleUnderline().run()} />
        <Tool label="Superskrip" icon={Superscript} active={s.sup} onClick={() => c().toggleSuperscript().run()} />
        <Tool label="Subskrip" icon={Subscript} active={s.sub} onClick={() => c().toggleSubscript().run()} />
        <Sep />
        <Tool label="Daftar berbutir" icon={List} active={s.bullet} onClick={() => c().toggleBulletList().run()} />
        <Tool label="Daftar bernomor" icon={ListOrdered} active={s.ordered} onClick={() => c().toggleOrderedList().run()} />
        <Tool label="Kutipan panjang" icon={TextQuote} active={s.quote} onClick={() => c().toggleBlockquote().run()} />
        <Sep />
        <Tool label="Sisipkan sitasi" icon={Quote} text="Sitasi" onClick={() => academic.openCitation()} />
        <InsertMenu
          items={[
            { label: "Sisipkan tabel", text: "Tabel", icon: Table, run: () => setTableDialog(true) },
            { label: "Sisipkan gambar", text: "Gambar", icon: ImageIcon, run: () => setImageDialog(true) },
            { label: "Sisipkan persamaan", text: "Persamaan", icon: Sigma, run: () => c().insertContent({ type: "equationBlock", attrs: { latex_math: "" } }).run() },
            { label: "Sisipkan referensi silang", text: "Referensi silang (Tabel 1, Gambar 2…)", icon: Link2, run: () => academic.openCrossRef() },
            { label: "Sisipkan catatan kaki", text: "Catatan kaki", icon: Asterisk, run: () => academic.openFootnote() },
            { label: "Halaman baru", text: "Halaman baru", icon: SeparatorHorizontal, run: () => c().insertContent({ type: "pageBreak" }).run() },
          ]}
        />
        <span className="flex-1" />
        <Tool label="Batalkan" icon={Undo2} shortcut="Ctrl+Z" disabled={!s.canUndo} onClick={() => c().undo().run()} />
        <Tool label="Ulangi" icon={Redo2} shortcut="Ctrl+Y" disabled={!s.canRedo} onClick={() => c().redo().run()} />
      </div>
      {s.inTable && (
        <div className="flex items-center gap-2 overflow-x-auto border-t border-border bg-subtle/60 py-1.5 text-sm">
          <span className="shrink-0 text-xs font-semibold">Tabel</span>
          <input
            aria-label="Judul tabel"
            disabled={s.table.numbered === false}
            className={`${inputBase} h-8 min-h-8 w-56 shrink-0 py-0 text-xs ${s.table.caption?.trim() || s.table.numbered === false ? "" : "border-danger"}`}
            placeholder="Judul tabel (wajib)"
            value={s.table.caption ?? ""}
            onChange={(e) => editor.commands.updateAttributes("table", { caption: e.target.value })}
          />
          <select aria-label="Lebar tabel" title="Lebar tabel" className={`${inputBase} h-8 min-h-8 shrink-0 py-0 text-xs`} value={String(s.table.width_ratio ?? 1)}
            onChange={(e) => editor.commands.updateAttributes("table", { width_ratio: Number(e.target.value) })}>
            <option value="1">Lebar penuh</option>
            <option value="0.75">Lebar 3/4</option>
            <option value="0.5">Lebar 1/2</option>
          </select>
          <select aria-label="Gaya garis tabel" title={TABLE_BORDER_STYLES.find((b) => b.id === (s.table.border_style ?? "three_line"))?.hint}
            className={`${inputBase} h-8 min-h-8 shrink-0 py-0 text-xs`} value={s.table.border_style ?? "three_line"}
            onChange={(e) => editor.commands.updateAttributes("table", { border_style: e.target.value })}>
            {TABLE_BORDER_STYLES.map((b) => <option key={b.id} value={b.id}>{b.label}</option>)}
          </select>
          <span className="hidden shrink-0 text-[11px] text-muted xl:inline">↔ tarik garis kolom</span>
          <TableMenu
            numbered={s.table.numbered !== false}
            note={s.table.note ?? ""}
            onNumbered={(v) => editor.commands.updateAttributes("table", { numbered: v })}
            onNote={(v) => editor.commands.updateAttributes("table", { note: v || null })}
            run={(cmd) => {
              const ch = c();
              if (cmd === "row") ch.addRowAfter().run();
              if (cmd === "col") ch.addColumnAfter().run();
              if (cmd === "delrow") ch.deleteRow().run();
              if (cmd === "delcol") ch.deleteColumn().run();
              if (cmd === "header") ch.toggleHeaderRow().run();
              if (cmd === "delete") ch.deleteTable().run();
            }}
          />
        </div>
      )}
      <InsertTableDialog
        open={tableDialog}
        onClose={() => setTableDialog(false)}
        onInsert={(caption, rows, cols, border_style) => {
          setTableDialog(false);
          c().insertTable({ rows, cols, withHeaderRow: true }).updateAttributes("table", { caption, border_style }).run();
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

function InsertTableDialog({ open, onClose, onInsert }: { open: boolean; onClose: () => void; onInsert: (caption: string, rows: number, cols: number, style: TableBorderStyle) => void }) {
  const [caption, setCaption] = useState("");
  const [style, setStyle] = useState<TableBorderStyle>("three_line");
  const [rows, setRows] = useState(3);
  const [cols, setCols] = useState(3);
  return (
    <Dialog open={open} onClose={onClose} title="Sisipkan tabel" wide>
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          onInsert(caption.trim(), rows, cols, style);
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
        <fieldset className="space-y-2">
          <legend className="text-sm font-medium">Gaya garis</legend>
          <TableStylePicker value={style} onChange={setStyle} />
          <p className="text-xs text-muted">{TABLE_BORDER_STYLES.find((b) => b.id === style)?.hint}. Bisa diubah nanti di bilah tabel.</p>
        </fieldset>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={!caption.trim()}>Sisipkan</Button>
        </div>
      </form>
    </Dialog>
  );
}

/** Menu "Sisipkan ▾": perintah yang jarang dipakai dikumpulkan agar toolbar tetap satu baris. */
function InsertMenu({ items }: { items: { label: string; text: string; icon: LucideIcon; run: () => void }[] }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => box.current && !box.current.contains(e.target as Node) && setOpen(false);
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);
  return (
    <div ref={box} className="relative">
      <button
        type="button"
        aria-label="Menu sisipkan"
        data-tour="insert-menu"
        aria-expanded={open}
        onMouseDown={(e) => e.preventDefault()}
        onClick={() => setOpen((o) => !o)}
        className={`inline-flex h-8 items-center gap-1 rounded-md px-2 text-[13px] font-medium transition-colors ${open ? "bg-accent-soft text-accent" : "text-foreground/80 hover:bg-subtle hover:text-foreground"}`}
      >
        <Plus aria-hidden className="size-4" /> Sisipkan <ChevronDown aria-hidden className="size-3.5" />
      </button>
      {open && (
        <div className="animate-pop fixed z-40 mt-1.5 w-64 origin-top-left rounded-xl border border-border bg-surface p-1 shadow-pop">
          {items.map(({ label, text, icon: Icon, run }) => (
            <button
              key={label}
              type="button"
              aria-label={label}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => { setOpen(false); run(); }}
              className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm hover:bg-subtle"
            >
              <Icon aria-hidden className="size-4 text-muted" /> {text}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

/** Pengaturan tabel yang jarang dipakai dalam satu menu agar bilah tabel tetap satu baris. */
function TableMenu({ numbered, note, onNumbered, onNote, run }: {
  numbered: boolean; note: string; onNumbered: (v: boolean) => void; onNote: (v: string) => void;
  run: (cmd: "row" | "col" | "delrow" | "delcol" | "header" | "delete") => void;
}) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => box.current && !box.current.contains(e.target as Node) && setOpen(false);
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [open]);
  const item = "flex w-full items-center rounded-md px-2.5 py-1.5 text-left text-sm hover:bg-subtle";
  return (
    <div ref={box} className="relative shrink-0">
      <button type="button" aria-expanded={open} onMouseDown={(e) => e.preventDefault()} onClick={() => setOpen((o) => !o)}
        className={`inline-flex h-8 items-center gap-1 rounded-md border border-border bg-surface px-2.5 text-xs font-medium ${open ? "border-border-strong" : ""}`}>
        Atur tabel <ChevronDown aria-hidden className="size-3.5" />
      </button>
      {open && (
        <div className="animate-pop fixed z-40 mt-1 w-64 rounded-xl border border-border bg-surface p-1.5 shadow-pop">
          <div className="grid grid-cols-2 gap-1">
            <button type="button" className={item} onMouseDown={(e) => e.preventDefault()} onClick={() => run("row")}>+ Baris</button>
            <button type="button" className={item} onMouseDown={(e) => e.preventDefault()} onClick={() => run("col")}>+ Kolom</button>
            <button type="button" className={item} onMouseDown={(e) => e.preventDefault()} onClick={() => run("delrow")}>− Baris</button>
            <button type="button" className={item} onMouseDown={(e) => e.preventDefault()} onClick={() => run("delcol")}>− Kolom</button>
          </div>
          <button type="button" className={item} onMouseDown={(e) => e.preventDefault()} onClick={() => run("header")}>Baris judul kolom</button>
          <label className={`${item} gap-2`}>
            <input type="checkbox" aria-label="Tabel tanpa nomor" checked={!numbered} onChange={(e) => onNumbered(!e.target.checked)} />
            Tanpa nomor (biodata)
          </label>
          <input aria-label="Catatan tabel" className={`${inputBase} mt-1 w-full py-1 text-xs`} placeholder="Sumber/keterangan (opsional)" value={note} onChange={(e) => onNote(e.target.value)} />
          <button type="button" className={`${item} mt-1 text-danger`} onMouseDown={(e) => e.preventDefault()} onClick={() => { setOpen(false); run("delete"); }}>Hapus tabel</button>
        </div>
      )}
    </div>
  );
}
