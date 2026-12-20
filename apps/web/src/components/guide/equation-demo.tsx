"use client";

// Demo di halaman Panduan: kolom persamaan yang sama dengan editor. Pengunjung mengisi kotak-kotaknya dan melihat
// hasilnya langsung, seperti preview halaman di editor. Tidak menyimpan apa pun.
import katex from "katex";
import "katex/dist/katex.min.css"; // hanya di halaman yang menampilkan rumus
import { useMemo, useState } from "react";
import { MathField } from "../editor/math-field";
import { hasEmptyBox } from "@/lib/editor/mathlive";

const START = "\\bar{x}=\\frac{\\placeholder{}+\\placeholder{}+\\placeholder{}}{\\placeholder{}}=\\placeholder{}";

export function EquationDemo() {
  const [latex, setLatex] = useState(START);
  const html = useMemo(
    () => katex.renderToString(latex.replace(/\\placeholder(\[[^\]]*\])?\{[^{}]*\}/g, "\\square"), { displayMode: true, throwOnError: false, trust: false, strict: "ignore", output: "html" }),
    [latex],
  );
  const empty = hasEmptyBox(latex);
  return (
    <div className="overflow-hidden rounded-xl border border-border bg-surface">
      <div className="space-y-2 p-4">
        <p className="text-sm font-medium">Coba isi kotaknya</p>
        <MathField value={latex} onChange={setLatex} autoFocus={false} />
        <p className="text-xs text-muted">Klik kotak pertama, ketik angka, lalu tekan Tab untuk pindah ke kotak berikutnya.</p>
      </div>
      <div className="border-t border-border bg-[#faf9f6] px-4 py-3">
        <div className="flex items-center justify-between gap-3 text-xs text-muted">
          <span>Preview halaman</span>
          <span className={empty ? "text-warning" : "text-teal"}>{empty ? "Masih ada kotak kosong" : "Lengkap, siap dicetak"}</span>
        </div>
        <div className="flex items-center gap-4 font-serif">
          <div className="min-w-0 flex-1 overflow-x-auto" dangerouslySetInnerHTML={{ __html: html }} />
          <span className="text-sm">(2.1)</span>
        </div>
      </div>
    </div>
  );
}
