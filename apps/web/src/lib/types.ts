// Bentuk respons API admin (lihat apps/api/app/modules/*/schemas.py).
import type { Role } from "./api";

export type ScopeType = Role["scope_type"];
export type RuleStatus = "unknown" | "extracted" | "verified" | "approved" | "deprecated" | "dummy";
export type VersionStatus = "draft" | "in_review" | "published" | "archived";

export type Length = { amount: number; unit: "cm" | "mm" | "pt" };
export type RuleValue = string | number | boolean | Length | null;

export type GuidelineSummary = {
  id: string;
  scope_type: ScopeType;
  scope_id: string | null;
  code: string;
  title: string;
  issuer: string | null;
  document_number: string | null;
  issued_on: string | null;
  effective_from: string | null;
  status: "draft" | "active" | "superseded" | "archived";
  page_count: number | null;
  printed_page_offset: number | null;
  notes: string | null;
  file_id?: string | null;
  created_at: string;
  rule_counts?: Partial<Record<RuleStatus, number>>;
  open_issues?: number;
  progress?: AuthoringProgress;
};

/** Progres menyusun template dari satu pedoman (GET /admin/guidelines). */
export type AuthoringProgress = {
  source_count: number;
  required_total: number;
  required_filled: number;
  required_approved: number;
  templates: { template_id: string; name: string; version_id: string; version: string; status: VersionStatus }[];
};

export type GuidelineRule = {
  id: string;
  guideline_id: string;
  code: string;
  rule_key: string;
  candidate_value: RuleValue;
  source_page: number | null;
  source_quote: string | null;
  extraction_method: "manual" | "ai_assisted" | "document_style";
  confidence: string | null;
  status: RuleStatus;
  note: string | null;
  source_file_id?: string | null;
  quote_check?: QuoteCheck | null;
  created_by: string | null;
  verified_by: string | null;
  verified_at: string | null;
  approved_by: string | null;
  approved_at: string | null;
};

export type GuidelineIssue = {
  id: string;
  code: string;
  description: string;
  pages: number[] | null;
  location: string | null;
  proposed_resolution: string | null;
  decision: string | null;
  status: "open" | "provisional" | "resolved";
  decided_by: string | null;
  decided_at: string | null;
};

export type TemplateVersion = {
  id: string;
  template_id: string;
  version: string;
  status: VersionStatus;
  schema_version: string;
  registry_version: string;
  layout_pack_name: string;
  layout_pack_version: string;
  is_dummy: boolean;
  content_hash: string | null;
  based_on_version_id: string | null;
  created_by: string | null;
  created_at: string;
  submitted_at: string | null;
  published_by: string | null;
  published_at: string | null;
  archived_at: string | null;
};

export type Template = {
  id: string;
  code: string;
  name: string;
  scope_type: ScopeType;
  scope_id: string | null;
  document_type_id: string;
  variant: string | null;
  is_base: boolean;
  status: "active" | "archived";
  created_at: string;
  versions?: TemplateVersion[];
};

export type TemplateRuleRow = {
  rule_key: string;
  value: RuleValue;
  status: RuleStatus;
  required: boolean;
  guideline_rule_id: string | null;
  guideline_rule_code: string | null;
  source_page: number | null;
  source_quote: string | null;
  override_reason: string | null;
  note: string | null;
};

export type StructureItem = {
  key: string;
  kind: "generated" | "editable";
  source?: string;
  render_as?: string;
  title?: string | null;
  toc_title?: string | null;
  default_headings?: string[];
  required?: boolean;
  repeatable?: boolean;
  [k: string]: unknown;
};

export type VersionDetail = {
  template: Template;
  version: TemplateVersion;
  rules: TemplateRuleRow[];
  structure: StructureItem[] | null;
  extends: { parent_version_id: string; parent_ref: string; priority: number }[];
  approvals: { id: string; reviewer_id: string; decision: "approve" | "request_changes" | "reject"; notes: string | null; decided_at: string }[];
};

export type CheckResult = {
  renderable: boolean;
  publishable: boolean;
  render_errors: string[];
  publish_blockers: string[];
};

export type RegistrySpec = {
  type: "enum" | "length" | "number" | "integer" | "spasi" | "string" | "boolean";
  required: boolean;
  values?: string[];
  catalog?: string;
  units?: string[];
  range_unit?: string;
  min?: number;
  max?: number;
  max_length?: number;
  note?: string;
};

export type Registry = {
  registry_version: string;
  rules: Record<string, RegistrySpec>;
  catalog: Record<string, Record<string, unknown> | string[]>;
};

export type OrgTree = {
  universities: { id: string; code: string; name: string }[];
  faculties: { id: string; code: string; name: string; university_id: string }[];
  departments: { id: string; code: string; name: string; faculty_id: string }[];
  study_programs: {
    id: string;
    code: string;
    name: string;
    faculty_id: string;
    department_id: string | null;
    degree_level: "D3" | "S1" | "S2" | "S3";
    degree_title: string | null;
  }[];
};

export type Person = { id: string; display_name: string; email: string };


export type QuoteCheck = "verified" | "page_corrected" | "unverifiable" | "not_found" | "document_style";

export type SourceKind = "guideline_pdf" | "template_pdf" | "template_docx";

export type GuidelineSource = {
  id: string;
  guideline_id: string;
  position: number;
  kind: SourceKind;
  file_id: string;
  filename: string | null;
  mime_type: string;
  size_bytes: number;
  page_count: number | null;
  scanned_pages: number;
  created_at: string;
};

export type WordSuggestion = {
  rule_key: string;
  value: RuleValue;
  evidence: string;
  existing_rule_id: string | null;
  existing_value: RuleValue;
  same_as_existing: boolean;
};

export type RuleHelp = {
  groups: { id: string; label: string; keys: string[] }[];
  descriptions: Record<string, string>;
  metadata_fields: string[];
};

export type SectionCatalogEntry = {
  type: string;
  label: string;
  group: string;
  repeatable: boolean;
  description: string;
  item: StructureItem;
};
