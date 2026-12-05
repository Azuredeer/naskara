import { describe, expect, it } from "vitest";
import type { Section } from "../doc-types";
import { friendly, isMetadataIssue, locate } from "./issues";

describe("friendly", () => {
  it("menyembunyikan id internal dan memakai bahasa mahasiswa", () => {
    expect(friendly("judul 'h-abc123' kosong")).toBe("Ada subjudul yang masih kosong");
    expect(friendly("persamaan 'eq-1': perintah \input tidak diizinkan")).toBe("Persamaan tidak dapat diproses: perintah \input tidak diizinkan");
    expect(friendly("persamaan 'eq-1' wajib bernomor menurut template")).toBe("Persamaan wajib bernomor menurut pedoman");
    expect(friendly("metadata 'dean.name' wajib diisi untuk halaman 'PENGESAHAN'")).toContain("Nama dekan belum diisi");
    expect(friendly("section 'BAB II' masih kosong")).toBe('Bagian "BAB II" masih kosong');
    expect(friendly("jumlah kata kunci 'keywords_id' 2, seharusnya 3–5")).toBe("Kata kunci: 2 kata kunci, pedoman meminta 3–5");
  });
  it("pesan tak dikenal tetap ditampilkan apa adanya", () => {
    expect(friendly("sesuatu yang baru")).toBe("sesuatu yang baru");
  });
  it("mengenali masalah metadata", () => {
    expect(isMetadataIssue("metadata 'year' wajib diisi untuk halaman 'Sampul'")).toBe(true);
    expect(isMetadataIssue("judul 'h' kosong")).toBe(false);
  });
});

describe("locate", () => {
  const sections = [
    { id: "s1", section_key: "chapter_1", title: null, content: { type: "doc", content: [{ type: "paragraph", attrs: { id: "p1" } }] } },
    { id: "s2", section_key: "chapter_2", title: null, content: { type: "doc", content: [
      { type: "bullet_list", attrs: { id: "l1" }, content: [{ type: "list_item", content: [{ type: "paragraph", attrs: { id: "deep" } }] }] },
    ] } },
  ] as unknown as Section[];
  it("memakai section_id bila masih ada", () => expect(locate(sections, { section_id: "s2", node_id: "p1" })).toBe("s2"));
  it("mencari section dari node bersarang", () => expect(locate(sections, { node_id: "deep" })).toBe("s2"));
  it("undefined bila node sudah dihapus", () => expect(locate(sections, { section_id: "x", node_id: "gone" })).toBeUndefined());
});
