import type { SchemaDoc } from "./editor/convert";
import type { FormatOption } from "./format-options";
import type { StructureItem } from "./types";

export type Person = { name: string; nip?: string | null };

export type Metadata = {
  title: string;
  author: string;
  title_en?: string | null;
  student_id?: string | null;
  birth_place_date?: string | null;
  degree?: string | null;
  study_program?: string | null;
  department?: string | null;
  faculty?: string | null;
  university?: string | null;
  city?: string | null;
  month?: string | null;
  year?: number | null;
  supervisors?: Person[];
  dean?: Person | null;
  program_coordinator?: Person | null;
  passed_date?: string | null;
  approved_date?: string | null;
  signed_date?: string | null;
  keywords_id?: string[];
  keywords_en?: string[];
  /** Pilihan format dokumen: {key pilihan template: value}. */
  format_options?: Record<string, string>;
};

export type Section = { id: string; section_key: string; title?: string | null; content: SchemaDoc };

export type DocContent = { schema_version: string; template_version_id: string; metadata: Metadata; sections: Section[] };

export type DocumentSummary = {
  progress?: { sections_written: number; sections_total: number; data_filled: number; data_total: number; percent: number } | null;
  id: string;
  title: string;
  status: "active" | "archived";
  template_version_id: string;
  template_code: string;
  template_name: string;
  template_version: string;
  head_version: number;
  created_at: string;
  updated_at: string;
  last_saved_at: string | null;
};

export type DocumentOut = DocumentSummary & { schema_version: string; content: DocContent };

export type TemplateSnapshot = {
  template: { code: string; name: string; version: string; is_dummy: boolean };
  rules: Record<string, { value: unknown; status: string }>;
  structure: StructureItem[];
  options?: FormatOption[];
};

export type Revision = {
  id: string;
  revision_no: number;
  head_version: number;
  reason: "render" | "periodic" | "manual" | "migration" | "restore";
  content_sha256: string;
  created_by: string | null;
  created_at: string;
};

export type Asset = {
  id: string;
  width_px: number;
  height_px: number;
  dpi: number | null;
  mime_type: string;
  size_bytes: number;
  original_filename: string | null;
  created_at: string;
  in_use: boolean;
};

export type RenderJob = {
  id: string;
  document_id: string;
  kind: "preview" | "export" | "draft";
  status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
  revision_no: number | null;
  error_code: string | null;
  error_message: string | null;
  error_node_id: string | null;
  requested_at: string;
  started_at: string | null;
  finished_at: string | null;
  page_count: number | null;
  expires_at: string | null;
  pdf_available: boolean;
  /** Teks yang melewati margin (kosong = semua dalam batas kertas). */
  warnings?: { width_pt: number; section_id: string | null; node_id: string | null; page_key: string | null }[];
  /** Bagian yang dapat diunduh terpisah (ekspor sebagian), urut cetak; pages = jumlah halaman. */
  parts?: { id: string; label: string; pages: number }[];
};
