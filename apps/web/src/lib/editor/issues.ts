// Masalah kelengkapan dari API (uskcore ValidationReport.issues) → kalimat untuk mahasiswa + lokasi di editor.
import type { Section } from "../doc-types";
import { walk } from "./convert";

export type Issue = { severity: "error" | "warning"; message: string; section_id: string | null; node_id: string | null };

export const META_LABEL: Record<string, string> = {
  title: "Judul", title_en: "Judul (Inggris)", author: "Nama", student_id: "NPM", birth_place_date: "Tempat, tanggal lahir",
  degree: "Gelar", study_program: "Program studi", department: "Departemen", faculty: "Fakultas", university: "Universitas",
  city: "Kota", month: "Bulan", year: "Tahun", "supervisors.0.name": "Nama pembimbing 1", "supervisors.1.name": "Nama pembimbing 2",
  "dean.name": "Nama dekan", "program_coordinator.name": "Nama koordinator prodi", passed_date: "Tanggal lulus",
  approved_date: "Tanggal disahkan", signed_date: "Tanggal pernyataan", keywords_id: "Kata kunci", keywords_en: "Keywords (Inggris)",
};

// Urutan penting: pola pertama yang cocok dipakai. ID internal (h-…, s-…) tidak ditampilkan ke mahasiswa.
const PATTERNS: [RegExp, (...m: string[]) => string][] = [
  [/^metadata '([^']+)' wajib diisi untuk halaman '([^']+)'$/, (k, page) => `${META_LABEL[k] ?? k} belum diisi (dipakai di ${page}) — lengkapi di Data dokumen`],
  [/^judul '[^']+' kosong$/, () => "Ada subjudul yang masih kosong"],
  [/^judul '[^']+' tidak boleh diakhiri titik$/, () => "Subjudul tidak boleh diakhiri titik"],
  [/^judul '[^']+' tingkat (\d+) melebihi batas template \((\d+)\)$/, (l, max) => `Subjudul tingkat ${l} melebihi batas pedoman (${max} tingkat)`],
  [/^keterangan '[^']+' tidak boleh diakhiri titik$/, () => "Judul tabel/gambar tidak boleh diakhiri titik"],
  [/^persamaan '[^']+' wajib bernomor menurut template$/, () => "Persamaan wajib bernomor menurut pedoman"],
  [/^persamaan '[^']+': (.*)$/, (why) => `Persamaan tidak dapat diproses: ${why}`],
  [/^referensi silang ke '[^']+' tidak ditemukan/, () => "Referensi silang menunjuk tabel/gambar/persamaan yang sudah dihapus atau tidak bernomor"],
  [/^sitasi ke referensi '[^']+' tidak ditemukan/, () => "Sitasi menunjuk referensi yang sudah dihapus dari pustaka"],
  [/^gambar '[^']+': aset '[^']+' tidak ditemukan/, () => "File gambar tidak ditemukan — sisipkan ulang gambarnya"],
  [/^section '(.+)' masih kosong$/, (name) => `Bagian "${name}" masih kosong`],
  [/^section '[^']+' wajib memiliki judul$/, () => "Bagian ini wajib diberi judul"],
  [/^section wajib '(.+)' belum ada$/, (name) => `Bagian wajib "${name}" belum ditambahkan — tambahkan dari daftar bagian di kiri`],
  [/^abstrak '[^']+' (\d+) kata, melebihi batas (\d+)$/, (n, max) => `Abstrak ${n} kata, melebihi batas ${max} kata`],
  [/^jumlah kata kunci '([^']+)' (\d+), seharusnya (.+)$/, (k, n, range) => `${META_LABEL[k] ?? k}: ${n} kata kunci, pedoman meminta ${range}`],
];

/** Ubah pesan teknis dari API menjadi kalimat untuk mahasiswa. */
export function friendly(msg: string): string {
  for (const [re, fn] of PATTERNS) {
    const m = msg.match(re);
    if (m) return fn(...m.slice(1));
  }
  return msg;
}

export const isMetadataIssue = (msg: string) => msg.startsWith("metadata '") || msg.startsWith("jumlah kata kunci");

/** Section yang memuat node (atau section itu sendiri); undefined bila sudah tidak ada. */
export function locate(sections: Section[], target: { section_id?: string | null; node_id?: string | null }): string | undefined {
  if (target.section_id && sections.some((s) => s.id === target.section_id)) return target.section_id;
  if (!target.node_id) return undefined;
  for (const s of sections) {
    if (s.id === target.node_id) return s.id;
    let hit = false;
    walk(s.content.content, (n) => {
      if (n.attrs?.id === target.node_id) hit = true;
    });
    if (hit) return s.id;
  }
  return undefined;
}
