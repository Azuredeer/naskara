import { describe, expect, it } from "vitest";
import { citationStyle, formatCitation, type Reference } from "./citation-format";

const r = (id: string, families: string[], year = 2002): Reference => ({ id, type: "article", title: "t", authors: families.map((f) => ({ family: f })), year });
const fmipa = citationStyle({ "citation.language": { value: "english" }, "citation.parenthetical_conjunction": { value: "and" } });

describe("pratinjau sitasi", () => {
  it("mengikuti aturan FMIPA (and / et al.)", () => {
    expect(formatCitation([r("a", ["Kim", "Lee"])], "parenthetical", null, fmipa)).toBe("(Kim and Lee, 2002)");
    expect(formatCitation([r("b", ["Miller", "A", "B"])], "parenthetical", null, fmipa)).toBe("(Miller et al., 2002)");
    expect(formatCitation([r("c", ["Kim"])], "narrative", null, fmipa)).toBe("Kim (2002)");
  });
  it("beberapa referensi & lokator", () => {
    expect(formatCitation([r("a", ["Kim"]), r("b", ["Pan"], 2010)], "parenthetical", "hlm. 3", fmipa)).toBe("(Kim, 2002; Pan, 2010, hlm. 3)");
  });
  it("gaya Indonesia dengan &", () => {
    const id = citationStyle({ "citation.language": { value: "indonesian" }, "citation.parenthetical_conjunction": { value: "&" } });
    expect(formatCitation([r("a", ["Kim", "Lee"])], "parenthetical", null, id)).toBe("(Kim & Lee, 2002)");
    expect(formatCitation([r("a", ["A", "B", "C"])], "parenthetical", null, id)).toBe("(A dkk., 2002)");
  });
  it("referensi hilang ditandai", () => {
    expect(formatCitation([undefined], "parenthetical", null, fmipa)).toBe("[referensi tidak ditemukan]");
  });
});
