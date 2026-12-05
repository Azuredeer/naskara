import { describe, expect, it } from "vitest";
import { matchPrograms, programOptions, scopeOptions, scopeQuery } from "./org";
import type { OrgTree } from "./types";

const org = {
  universities: [{ id: "u1", code: "USK", name: "Universitas Syiah Kuala" }, { id: "u2", code: "UIN", name: "UIN Ar-Raniry" }],
  faculties: [
    { id: "f1", code: "FMIPA", name: "FMIPA", university_id: "u1" },
    { id: "f2", code: "FT", name: "Fakultas Teknik", university_id: "u1" },
    { id: "f3", code: "FST", name: "Fakultas Sains dan Teknologi", university_id: "u2" },
  ],
  departments: [],
  study_programs: [
    { id: "p1", code: "INF", name: "Informatika", faculty_id: "f1" },
    { id: "p2", code: "TS", name: "Teknik Sipil", faculty_id: "f2" },
    { id: "p3", code: "TI", name: "Teknologi Informasi", faculty_id: "f3" },
  ],
} as unknown as OrgTree;

describe("pencarian prodi", () => {
  const options = programOptions(org);
  it("menyertakan fakultas & kampus dan terurut", () => {
    // kampus → fakultas → prodi, menurut abjad: UIN Ar-Raniry; USK (Fakultas Teknik, FMIPA)
    expect(options.map((o) => o.id)).toEqual(["p3", "p2", "p1"]);
    expect(options.find((o) => o.id === "p3")).toMatchObject({ faculty: "Fakultas Sains dan Teknologi", university: "UIN Ar-Raniry" });
  });
  it("semua kata harus cocok, di nama prodi/fakultas/kampus, tanpa beda huruf besar", () => {
    expect(matchPrograms(options, "informa").map((o) => o.id)).toEqual(["p3", "p1"]);  // Teknologi Informasi, Informatika
    expect(matchPrograms(options, "informatika").map((o) => o.id)).toEqual(["p1"]);
    expect(matchPrograms(options, "teknik syiah").map((o) => o.id)).toEqual(["p2"]);
    expect(matchPrograms(options, "raniry").map((o) => o.id)).toEqual(["p3"]);
    expect(matchPrograms(options, "   ")).toEqual([]);
  });
});

describe("pilihan cakupan", () => {
  it("admin fakultas: fakultasnya lalu prodi di bawahnya", () => {
    const o = scopeOptions([{ scope_type: "faculty", scope_id: "f1", label: "USK · FMIPA" }], org);
    expect(o.map((x) => [x.scope_type, x.scope_id, x.depth])).toEqual([["faculty", "f1", 0], ["study_program", "p1", 1]]);
  });
  it("super admin: semua kampus, fakultas, prodi berjenjang tanpa duplikat", () => {
    const o = scopeOptions([{ scope_type: "global", scope_id: null, label: "Semua kampus" }], org);
    expect(o[0]).toMatchObject({ scope_type: "global", depth: 0 });
    expect(o.filter((x) => x.scope_type === "university").map((x) => x.depth)).toEqual([1, 1]);
    expect(o.filter((x) => x.scope_type === "study_program")).toHaveLength(3);
    expect(new Set(o.map((x) => x.key)).size).toBe(o.length);
  });
  it("query string", () => {
    expect(scopeQuery({ key: "global:", scope_type: "global", scope_id: null, label: "", depth: 0 })).toBe("scope_type=global");
    expect(scopeQuery({ key: "faculty:f1", scope_type: "faculty", scope_id: "f1", label: "", depth: 0 })).toBe("scope_type=faculty&scope_id=f1");
  });
});
