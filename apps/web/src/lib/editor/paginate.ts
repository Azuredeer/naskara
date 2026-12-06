// Pemotongan halaman pratinjau (mendekati LaTeX): teks dipotong di batas baris, tanpa menyisakan 1 baris di bawah
// halaman; subjudul ikut pindah bersama isinya; tabel/gambar/persamaan tidak terbelah. Fungsi murni (Vitest).

export type FlowBlock = { top: number; height: number; kind: "text" | "heading" | "atomic" };

/** Posisi awal setiap halaman (px dalam aliran konten). */
export function pageBreaks(blocks: FlowBlock[], pageH: number, lineH: number): number[] {
  const total = blocks.reduce((m, b) => Math.max(m, b.top + b.height), 0);
  const starts = [0];
  let start = 0;
  let guard = 0;
  while (start + pageH < total - 0.5 && guard++ < 500) {
    const target = start + pageH;
    const b = blocks.find((x) => x.top <= target && target < x.top + x.height);
    let brk = target;
    if (b) {
      if (b.kind === "text") {
        const lines = Math.floor((target - b.top) / lineH + 1e-6);
        brk = lines < 2 ? b.top : b.top + lines * lineH;          // hindari 1 baris yatim di bawah halaman
        const remaining = b.top + b.height - brk;
        if (remaining > 0 && remaining < lineH * 1.5 && lines >= 2) brk -= lineH;   // hindari 1 baris janda di atas
      } else {
        brk = b.top;                                             // blok utuh pindah ke halaman berikutnya
      }
    }
    // Subjudul tepat sebelum titik potong ikut pindah (jangan tertinggal sendirian di bawah halaman).
    const prev = blocks.filter((x) => x.top + x.height <= brk + 0.5).at(-1);
    if (prev?.kind === "heading" && prev.top > start) brk = prev.top;
    if (brk <= start + lineH) brk = target;                      // blok lebih tinggi dari satu halaman: potong paksa
    starts.push(brk);
    start = brk;
  }
  return starts;
}
