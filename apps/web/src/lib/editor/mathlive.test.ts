import { describe, expect, it } from "vitest";
import { hasEmptyBox, normalizeMathLive, paletteToMathLive, stripEmptyBoxes } from "./mathlive";

describe("normalizeMathLive", () => {
  it("menerjemahkan perintah khusus MathLive ke perintah standar", () => {
    expect(normalizeMathLive("\\mleft(x\\mright)\\le 2\\ne 3")).toBe("\\left(x\\right)\\leq 2\\neq 3");
    expect(normalizeMathLive("\\operatorname{sen}x")).toBe("\\mathrm{sen}x");
    expect(normalizeMathLive("\\differentialD x\\exponentialE")).toBe("d xe");
  });
  it("tidak mengubah \\left dan \\leq yang sudah standar", () => {
    expect(normalizeMathLive("\\left(a\\right)\\leq b")).toBe("\\left(a\\right)\\leq b");
  });
});

describe("kotak isian", () => {
  it("mendeteksi dan menghapus kotak kosong", () => {
    const s = "\\frac{\\placeholder{}}{2}";
    expect(hasEmptyBox(s)).toBe(true);
    expect(stripEmptyBoxes(s)).toBe("\\frac{}{2}");
  });
  it("palet menjadi perintah sisip dengan kotak isian", () => {
    expect(paletteToMathLive("\\frac{|}{}")).toBe("\\frac{#?}{#?}");
    expect(paletteToMathLive("\\sqrt[|]{}")).toBe("\\sqrt[#?]{#?}");
    expect(paletteToMathLive("\\alpha ")).toBe("\\alpha");
  });
  it("rumus isi nilai: setiap angka menjadi kotak, kursor di kotak pertama", () => {
    expect(paletteToMathLive("\\bar{x} = \\frac{| + {} + {}}{{}} = {}")).toBe("\\bar{x} = \\frac{#? + {#?} + {#?}}{{#?}} = {#?}");
    expect(paletteToMathLive("c = \\sqrt{|^2 + {}^2} = {}")).toBe("c = \\sqrt{#?^2 + {#?}^2} = {#?}");
  });
});
