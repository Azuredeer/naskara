"use client";

// Visual beranda: satu halaman A4 tugas akhir dengan garis ukur bergaya redline yang menunjukkan aturan pedoman
// (margin kiri 3,5 cm, margin lain 3 cm, nomor halaman kanan bawah). Skala halaman nyata: 21 cm = lebar halaman.
// Dibuat dari teks dan CSS, bukan gambar; hanya satu gerak masuk saat dimuat.
import { useReducedMotion } from "motion/react";
import * as m from "motion/react-m";

const PARAGRAPHS = [
  "Kualitas air sumur di kawasan pesisir Banda Aceh menurun sejak dua dekade terakhir. Intrusi air laut dan padatnya permukiman membuat kadar klorida dan bakteri koliform pada sebagian sumur warga melampaui ambang baku mutu air minum.",
  "Pemantauan rutin belum menjangkau sumur-sumur pribadi, sehingga data yang tersedia tersebar dan tidak seragam. Penelitian ini mengukur parameter fisika, kimia, dan mikrobiologi pada 40 sumur di tiga kecamatan untuk memetakan sebaran tingkat pencemarannya.",
];

/** cm → persen lebar halaman A4 (21 cm) */
const w = (cm: number) => `${(cm / 21) * 100}%`;
/** cm → persen tinggi halaman A4 (29,7 cm) */
const h = (cm: number) => `${(cm / 29.7) * 100}%`;

export function HeroVisual() {
  const reduce = useReducedMotion();
  return (
    <m.div
      aria-hidden
      className="relative mx-auto mb-16 w-full max-w-[400px] select-none"
      initial={reduce ? false : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1], delay: 0.1 }}
    >
      {/* halaman di bawahnya: dokumen, bukan selembar kertas */}
      <div className="absolute inset-0 translate-x-3 translate-y-3 rounded-[3px] border border-border bg-[#fbfbfc] light-scope" />
      <div className="light-scope relative aspect-[210/297] rounded-[3px] border border-border bg-white shadow-[0_1px_2px_rgb(31_27_22/0.06),0_24px_48px_rgb(31_27_22/0.10)] [container-type:inline-size]">
        {/* garis bantu margin (putus-putus, biru tinta) */}
        <div className="absolute border border-dashed border-accent/25" style={{ left: w(3.5), right: w(3), top: h(3), bottom: h(3) }} />

        {/* isi halaman, ukuran huruf mengikuti skala 12 pt pada kertas 21 cm */}
        <div className="absolute font-serif text-[#1b1b1b]" style={{ left: w(3.5), right: w(3), top: h(3), bottom: h(3), fontSize: "2cqw", lineHeight: 1.5 }}>
          <p className="text-center font-bold" style={{ fontSize: "2.1cqw" }}>BAB I</p>
          <p className="text-center font-bold" style={{ fontSize: "2.1cqw" }}>PENDAHULUAN</p>
          <p className="mt-[3.2cqw] font-bold">1.1&nbsp;&nbsp;Latar Belakang</p>
          {PARAGRAPHS.map((p) => (
            <p key={p} className="mt-[0.6cqw] text-justify" style={{ textIndent: "5.9cqw", hyphens: "auto" }} lang="id">{p}</p>
          ))}
          <p className="mt-[3cqw] text-center">Tabel 1.1 Parameter kualitas air yang diukur</p>
          <table className="mt-[1cqw] w-full border-y-[0.25cqw] border-[#1b1b1b]" style={{ fontSize: "1.8cqw", lineHeight: 1.35 }}>
            <thead><tr className="border-b-[0.15cqw] border-[#1b1b1b] text-left"><th className="py-[0.5cqw] font-bold">Parameter</th><th className="font-bold">Satuan</th><th className="font-bold">Baku mutu</th></tr></thead>
            <tbody>
              {[["Klorida", "mg/L", "250"], ["Total koliform", "CFU/100 mL", "0"], ["pH", "–", "6,5–8,5"], ["Kekeruhan", "NTU", "3"]].map((r) => (
                <tr key={r[0]}>{r.map((c, i) => <td key={i} className="py-[0.3cqw]">{c}</td>)}</tr>
              ))}
            </tbody>
          </table>
          <p className="mt-[3cqw] font-bold">1.2&nbsp;&nbsp;Rumusan Masalah</p>
          <p className="mt-[0.6cqw] text-justify" style={{ textIndent: "5.9cqw" }}>
            Bagaimana sebaran kadar klorida dan koliform pada sumur warga di kawasan pesisir, dan faktor apa yang paling
            berpengaruh?
          </p>
        </div>
        <span className="absolute font-serif text-[#1b1b1b]" style={{ right: w(3), bottom: h(1.6), fontSize: "2cqw" }}>1</span>

        {/* garis ukur */}
        <div className="measure" style={{ left: 0, width: w(3.5), top: h(14) }}><span>3,5 cm</span></div>
        <div className="measure" style={{ right: 0, width: w(3), top: h(19) }}><span>3 cm</span></div>
        <div className="measure measure-v" style={{ top: 0, height: h(3), left: "62%" }}><span>3 cm</span></div>
      </div>

      {/* keterangan aturan, dirujuk ke pedoman: di bawah halaman, garis penunjuk naik ke nomor halaman */}
      <span className="absolute hidden w-px bg-accent/60 sm:block" style={{ right: `calc(${w(3)} + 0.8%)`, top: `calc(100% - ${h(1.1)})`, height: `calc(${h(1.1)} + 28px)` }} />
      <div className="absolute right-0 top-[calc(100%+28px)] hidden rounded-lg border border-border bg-surface px-3 py-2 text-xs shadow-[0_8px_24px_rgb(31_27_22/0.08)] sm:block">
        <p className="font-medium text-foreground">Nomor halaman kanan bawah</p>
        <p className="mt-0.5 font-mono text-[11px] text-faint">Pedoman fakultas, hlm. 51</p>
      </div>
    </m.div>
  );
}
