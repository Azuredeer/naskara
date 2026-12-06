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
      table: e.getAttributes("table") as { caption?: string; note?: string | null; numbered?: boolean; width_ratio?: number },
    }),
  });
  const [tableDialog, setTableDialog] = useState(false);
  const [imageDialog, setImageDialog] = useState(false);
  const academic = useAcademic();
  const c = () => editor.chain().focus();

  return (
    <div className="sticky top-3 z-10 rounded-2xl border-2 border-ink bg-surface/95 shadow-pop backdrop-blur-md">
      <div className="flex flex-wrap items-center gap-0.5 px-2 py-1.5">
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
        <div className="flex flex-wrap items-center gap-2 rounded-b-2xl border-t border-border bg-subtle/60 px-3 py-1.5 text-sm">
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
          <label className="flex items-center gap-1 text-xs">
            Lebar
            <select aria-label="Lebar tabel" className={`${inputBase} h-8 min-h-8 py-0 text-xs`} value={String(s.table.width_ratio ?? 1)}
              onChange={(e) => editor.commands.updateAttributes("table", { width_ratio: Number(e.target.value) })}>
              <option value="1">Penuh</option>
              <option value="0.75">3/4 halaman</option>
              <option value="0.5">1/2 halaman</option>
            </select>
          </label>
          <span className="text-[11px] text-muted" title="Tarik garis antarkolom di tabel untuk mengatur lebar kolom">↔ tarik garis kolom</span>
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
        aria-expanded={open}
        onMouseDown={(e) => e.preventDefault()}
        onClick={() => setOpen((o) => !o)}
        className={`inline-flex h-8 items-center gap-1 rounded-md px-2 text-[13px] font-medium transition-colors ${open ? "bg-accent-soft text-accent" : "text-foreground/80 hover:bg-subtle hover:text-foreground"}`}
      >
        <Plus aria-hidden className="size-4" /> Sisipkan <ChevronDown aria-hidden className="size-3.5" />
      </button>
      {open && (
        <div className="animate-pop absolute left-0 z-30 mt-1.5 w-64 origin-top-left rounded-xl border-2 border-ink bg-surface p-1 shadow-pop">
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
