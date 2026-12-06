import { describe, expect, it } from "vitest";
import { pageBreaks } from "./paginate";

const L = 20; // tinggi baris
describe("pageBreaks", () => {
  it("satu halaman bila muat", () => {
    expect(pageBreaks([{ top: 0, height: 300, kind: "text" }], 400, L)).toEqual([0]);
  });
  it("memotong paragraf di batas baris", () => {
    // paragraf 0–1000; halaman 410 → potong di 400 (20 baris), lalu 800
    expect(pageBreaks([{ top: 0, height: 1000, kind: "text" }], 410, L)).toEqual([0, 400, 800]);
  });
  it("subjudul di bawah halaman ikut pindah bersama isinya", () => {
    const blocks = [
      { top: 0, height: 360, kind: "text" as const },
      { top: 370, height: 30, kind: "heading" as const },
      { top: 400, height: 200, kind: "text" as const },
    ];
    expect(pageBreaks(blocks, 410, L)[1]).toBe(370);
  });
  it("tabel tidak terbelah", () => {
    const blocks = [{ top: 0, height: 300, kind: "text" as const }, { top: 300, height: 200, kind: "atomic" as const }];
    expect(pageBreaks(blocks, 400, L)).toEqual([0, 300]);
  });
});
