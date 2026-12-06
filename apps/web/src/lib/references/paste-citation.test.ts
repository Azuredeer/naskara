import { describe, expect, it } from "vitest";
import { extractDoi, guessCitation, isBibtex } from "./paste-citation";

// Contoh dalam bentuk persis seperti tombol "Kutip" Google Scholar.
const SCHOLAR = {
  MLA: 'Kim, Jae, and Sung Lee. "Growth of tilapia under thermal stress." Journal of Aquaculture Science 12.3 (2002): 45-67.',
  APA: "Kim, J., & Lee, S. (2002). Growth of tilapia under thermal stress. Journal of Aquaculture Science, 12(3), 45-67.",
  Chicago: 'Kim, Jae, and Sung Lee. "Growth of tilapia under thermal stress." Journal of Aquaculture Science 12, no. 3 (2002): 45-67.',
  Harvard: "Kim, J. and Lee, S., 2002. Growth of tilapia under thermal stress. Journal of Aquaculture Science, 12(3), pp.45-67.",
  Vancouver: "Kim J, Lee S. Growth of tilapia under thermal stress. Journal of Aquaculture Science. 2002;12(3):45-67.",
};

describe("paste-citation", () => {
  it.each(Object.entries(SCHOLAR))("mengenali format %s dari Google Scholar", (style, text) => {
    const g = guessCitation(text);
    expect(g.style).toBe(style);
    expect(g.reference).toMatchObject({
      type: "article", year: 2002, title: "Growth of tilapia under thermal stress",
      container_title: "Journal of Aquaculture Science", volume: "12", issue: "3", pages: "45-67",
    });
    expect(g.reference.authors?.map((a) => a.family)).toEqual(["Kim", "Lee"]);
    expect(g.missing).toEqual([]);
  });

  it("mengambil DOI dari teks kutipan", () => {
    expect(extractDoi("... 45-67. https://doi.org/10.1016/j.aqua.2020.735.")).toBe("10.1016/j.aqua.2020.735");
    expect(guessCitation(`${SCHOLAR.APA} doi:10.1000/xyz123`).reference.doi).toBe("10.1000/xyz123");
  });

  it("APA dengan tiga penulis & organisasi; BibTeX dikenali", () => {
    const g = guessCitation("Ali, M. A., Putri, R., & Zain, T. (2021). Kualitas air sungai. Jurnal Biologi, 5(1), 1-10.");
    expect(g.reference.authors).toEqual([{ family: "Ali", given: "M. A." }, { family: "Putri", given: "R." }, { family: "Zain", given: "T." }]);
    expect(isBibtex("  @article{kim2002,\n title={x}}")).toBe(true);
    expect(isBibtex(SCHOLAR.APA)).toBe(false);
  });

  it("teks yang tidak dikenali tetap diisi sebisanya dan menandai yang kurang", () => {
    const g = guessCitation("Catatan kuliah biologi 2019");
    expect(g.style).toBe("tidak dikenal");
    expect(g.missing).toContain("penulis");
  });
});
