# Desain ERD & Arsitektur Database

| | |
|---|---|
| Status | **Disetujui** (2026-12-04); 0001–0003 terimplementasi di M2, 0004–0005 di M3a, 0006 di M4a, 0007 di M5a, 0008 di M7a, 0009 di M8a, 0010 (impor referensi), 0011 (ekstraksi pedoman) |
| Versi | 0.5 (penyesuaian saat implementasi M2–M5a) |
| Tanggal | 2026-12-04 |
| DBMS | PostgreSQL 16 |
| Dasar | PRD §9, workbook sheet *Data Model*, desain teknis §7, ADR-003/004/005/009/010, hasil PoC (`packages/schemas/`, template FMIPA) |

Dokumen ini menjadi dasar migrasi Alembic pada M2 (identitas & organisasi), M3 (pedoman & template), M4 (dokumen), dan M5 (rendering).

---

## 1. Prinsip

1. **Relasional untuk identitas, relasi, status, kepemilikan, provenance, dan audit.** JSONB hanya untuk data yang memang hierarkis dan dibaca utuh: konten dokumen, struktur template, dan snapshot konfigurasi hasil resolusi.
2. **Provenance harus punya foreign key.** Nilai aturan template disimpan per baris (`template_version_rules`) dan menunjuk `guideline_rules`. Asal tiap nilai bisa ditelusuri lewat SQL, bukan dengan menggali JSON.
3. **Immutability di dua lapis:** service layer **dan** trigger database. Versi template yang sudah `published`, revisi dokumen, dan audit log tidak bisa diubah.
4. **Satu kontrak untuk renderer:** renderer hanya membaca `template_versions.resolved_config_json` (snapshot beku) dan `document_revisions.content_json`.
5. **File biner tidak masuk DB.** Pedoman, gambar, PDF, dan log ada di object storage; DB menyimpan metadata dan checksum di `stored_files`.
6. **Konvensi:**
   - PK `uuid`, diisi UUIDv7 dari aplikasi supaya terurut waktu dan ramah indeks.
   - Waktu memakai `timestamptz` (UTC).
   - Email disimpan `text` dan dinormalisasi huruf kecil oleh aplikasi; keunikan dijaga indeks `UNIQUE (lower(email))`. Tanpa extension `citext`, sehingga skema berjalan di PostgreSQL mana pun (revisi M2).
   - Nama tabel jamak, `snake_case`.
   - *Soft delete* (`deleted_at`) hanya untuk data milik pengguna.

---

## 2. Peta domain

```mermaid
flowchart LR
  subgraph A[Organisasi & Akses]
    U[users] --- RA[role_assignments]
    UNI[universities] --- FAC[faculties] --- DEP[departments]
    FAC --- SP[study_programs]
  end
  subgraph B[Pedoman & Template]
    G[guidelines] --- GR[guideline_rules]
    G --- GI[guideline_issues]
    T[templates] --- TV[template_versions]
    TV --- TVR[template_version_rules]
    TVR -. provenance .-> GR
    TV --- TA[template_approvals]
    TV --- TVE[template_version_extends]
  end
  subgraph C[Dokumen & Referensi]
    D[documents] --- DR[document_revisions]
    D --- DA[document_assets]
    D --- DC[document_citations]
    BR[bib_references] --- DC
  end
  subgraph E[Rendering & Audit]
    RJ[render_jobs] --- RO[render_outputs]
    SF[stored_files]
    AL[audit_logs]
  end
  D -- pinned --> TV
  RJ --> DR
  RO --> SF
  G --> SF
  DA --> SF
```

---

## 3. ERD per domain

### 3.1 Organisasi & akses

```mermaid
erDiagram
  universities ||--o{ faculties : has
  faculties ||--o{ departments : has
  faculties ||--o{ study_programs : has
  departments ||--o{ study_programs : groups
  users ||--o{ role_assignments : has
  users ||--o{ sessions : has

  universities {
    uuid id PK
    text code UK
    text name
    timestamptz created_at
  }
  faculties {
    uuid id PK
    uuid university_id FK
    text code
    text name
  }
  departments {
    uuid id PK
    uuid faculty_id FK
    text code
    text name
  }
  study_programs {
    uuid id PK
    uuid faculty_id FK
    uuid department_id FK "nullable"
    text code
    text name
    degree_level degree_level
    text degree_title "mis. Sarjana Sains"
  }
  users {
    uuid id PK
    text email UK "unik lower(email)"
    text password_hash "nullable bila SSO"
    text display_name
    text student_id "NPM, nullable"
    uuid study_program_id FK "nullable"
    user_status status
    text external_provider "nullable"
    text external_subject "nullable"
    timestamptz created_at
    timestamptz last_login_at
  }
  role_assignments {
    uuid id PK
    uuid user_id FK
    app_role role
    scope_type scope_type
    uuid scope_id "nullable bila global"
    uuid granted_by FK
    timestamptz granted_at
    timestamptz revoked_at
  }
  sessions {
    text id PK "hash token"
    uuid user_id FK
    text csrf_token_hash
    inet ip
    text user_agent
    timestamptz created_at
    timestamptz expires_at
    timestamptz revoked_at
  }
```

Catatan:
- `departments` ditambahkan karena pedoman FMIPA menyebut "Program Studi … Departemen …" di halaman judul.
- `degree_title` dipakai placeholder `{degree}` di halaman judul.
- `role_assignments` membatasi admin dan approver per fakultas atau prodi (desain teknis §8). Pembuat versi template tidak boleh menyetujui versinya sendiri.
- `sessions` disimpan di PostgreSQL agar sesi bisa dicabut dan diaudit (ADR-010). Kalau beban tinggi, bisa dipindah ke Redis tanpa mengubah tabel lain.

### 3.2 Pedoman & template

```mermaid
erDiagram
  guidelines ||--o{ guideline_rules : contains
  guidelines ||--o{ guideline_issues : has
  guidelines |o--o| guidelines : supersedes
  stored_files ||--o{ guidelines : "file PDF"
  document_types ||--o{ templates : "jenis"
  templates ||--o{ template_versions : versions
  template_versions ||--o{ template_version_rules : "nilai aturan"
  guideline_rules |o--o{ template_version_rules : "provenance"
  template_versions ||--o{ template_version_extends : child
  template_versions ||--o{ template_version_extends : parent
  template_versions ||--o{ template_approvals : reviewed
  template_versions |o--o| template_versions : "based_on"
  institution_assets }o--|| stored_files : file

  guidelines {
    uuid id PK
    scope_type scope_type
    uuid scope_id
    text code UK "mis. FMIPA-USK-2024"
    text title
    text issuer
    text document_number "nomor SK"
    date issued_on
    date effective_from
    uuid supersedes_id FK
    guideline_status status
    uuid file_id FK
    int page_count
    int printed_page_offset "hlm. tercetak -> PDF"
    uuid uploaded_by FK
    timestamptz created_at
  }
  guideline_rules {
    uuid id PK
    uuid guideline_id FK
    text code UK "mis. FMIPA-USK-2024-R031"
    text rule_key "dari rule registry"
    jsonb candidate_value
    int source_page "hlm. tercetak"
    text source_quote
    extraction_method extraction_method
    numeric confidence "nullable"
    rule_status status
    text note
    uuid created_by FK
    uuid verified_by FK
    timestamptz verified_at
    uuid approved_by FK
    timestamptz approved_at
  }
  guideline_issues {
    uuid id PK
    uuid guideline_id FK
    text code "K1..K13"
    text description
    int_array pages
    text proposed_resolution
    text decision
    issue_status status
    uuid decided_by FK
    timestamptz decided_at
  }
  document_types {
    uuid id PK
    text code UK
    text name
  }
  templates {
    uuid id PK
    text code UK
    text name
    scope_type scope_type
    uuid scope_id
    uuid document_type_id FK
    text variant "empirical, literature_review"
    bool is_base "untuk pewarisan"
    template_status status
    uuid created_by FK
    timestamptz created_at
  }
  template_versions {
    uuid id PK
    uuid template_id FK
    text version "semver"
    version_status status
    text schema_version
    text registry_version
    text layout_pack_name
    text layout_pack_version
    jsonb structure_json
    jsonb resolved_config_json "diisi saat publish"
    jsonb resolution_trace_json
    char64 content_hash
    bool is_dummy
    uuid based_on_version_id FK
    uuid created_by FK
    timestamptz submitted_at
    uuid published_by FK
    timestamptz published_at
    timestamptz archived_at
  }
  template_version_rules {
    uuid id PK
    uuid template_version_id FK
    text rule_key
    jsonb value "null = unknown"
    rule_status status
    uuid guideline_rule_id FK "provenance"
    uuid inherited_from_version_id FK
    text override_reason
    text note "keputusan PO, mis. K10"
  }
  template_version_extends {
    uuid child_version_id PK
    uuid parent_version_id PK
    int priority
  }
  template_approvals {
    uuid id PK
    uuid template_version_id FK
    uuid reviewer_id FK
    approval_decision decision
    text notes
    timestamptz decided_at
  }
  institution_assets {
    uuid id PK
    scope_type scope_type
    uuid scope_id
    text asset_key "mis. usk-logo"
    uuid file_id FK
  }
```

Catatan:
- **Rule registry** (daftar `rule_key` yang sah) tetap berupa file berversi di repo (`packages/schemas/rule-registry.json`). DB menyimpan `registry_version` di tiap versi template. Validasi `rule_key` dan nilainya dilakukan service memakai registry versi tersebut.
- **Layout pack** juga artefak kode. DB hanya mencatat nama dan versinya.
- `guideline_issues` menyimpan konflik di dalam pedoman beserta keputusannya (seperti K1–K13 di `docs/04`), supaya keputusan sementara tidak hilang.
- `institution_assets` menyimpan logo resmi yang dirujuk lewat `params.logo_asset` di structure template.

**Penyesuaian saat implementasi M3a (v0.3):**
- Kolom tambahan: `guidelines.notes` (catatan konteks, mis. pedoman yang digantikan) dan `guideline_issues.location` (teks lokasi seperti "hlm. 46 vs 106" di samping `pages`).
- **Provenance dijaga struktural.** Baris `template_version_rules` berstatus `extracted/verified/approved` wajib menaut `guideline_rule_id` (CHECK `status_needs_source`). Nilai non-null tanpa tautan hanya boleh berstatus `dummy`, dan `null` berarti `unknown` (CHECK `null_is_unknown`).
- Nilai baris yang tertaut **mengikuti** `guideline_rules.candidate_value`. Interpretasi nilai hanya hidup di tingkat pedoman. Versi draft disinkronkan otomatis saat aturan pedoman berubah; versi in_review/published tidak disentuh, dan publish menolak bila aturan pedoman berubah sejak versi diajukan.
- Template hanya boleh menaut aturan dari pedoman di scope yang sama atau di atasnya (pedoman fakultas → template fakultas/prodi).
- Aturan yang diwarisi **tidak** disimpan sebagai baris. Hasil resolusi hanya ada di `resolved_config_json` + `resolution_trace_json` saat publish (ADR-005). Kolom `inherited_from_version_id` disiapkan untuk keperluan nanti.
- `published_by <> created_by` dijaga CHECK `publisher_not_creator` (C9), selain trigger pada `template_approvals`.
- Verifikasi aturan pedoman cukup berdasarkan peran `template_approver` di scope pedoman (keputusan PO 2026-12-04, tanpa aturan empat mata).

### 3.3 Dokumen & referensi

```mermaid
erDiagram
  users ||--o{ documents : owns
  template_versions ||--o{ documents : "pinned by"
  study_programs ||--o{ documents : "untuk"
  documents ||--o{ document_revisions : snapshots
  documents ||--o{ document_assets : uses
  stored_files ||--o{ document_assets : file
  documents ||--o{ document_citations : "indeks sitasi"
  bib_references ||--o{ document_citations : cited
  users ||--o{ bib_references : owns
  documents ||--o{ document_template_migrations : migrated

  documents {
    uuid id PK
    uuid owner_id FK
    uuid template_version_id FK "dikunci"
    uuid study_program_id FK
    text title "denormalisasi untuk daftar"
    document_status status
    text schema_version
    jsonb content_json "head: metadata + sections"
    int head_version "optimistic concurrency"
    timestamptz last_saved_at
    timestamptz created_at
    timestamptz updated_at
    timestamptz deleted_at
  }
  document_revisions {
    uuid id PK
    uuid document_id FK
    int revision_no
    int head_version
    jsonb content_json
    char64 content_sha256
    revision_reason reason
    uuid created_by FK
    timestamptz created_at
  }
  document_assets {
    uuid id PK "dipakai sebagai asset_id di JSON"
    uuid document_id FK
    uuid file_id FK
    int width_px
    int height_px
    int dpi "nullable"
    timestamptz created_at
    timestamptz deleted_at
  }
  bib_references {
    uuid id PK "dipakai sebagai reference_id di JSON"
    uuid owner_id FK
    reference_type type
    text title
    jsonb authors "family, given, organization"
    int year
    text container_title "jurnal / prosiding"
    text publisher
    text volume
    text issue
    text pages
    text doi
    text url
    date accessed_on
    jsonb extra
    timestamptz created_at
    timestamptz updated_at
    timestamptz deleted_at
  }
  document_citations {
    uuid document_id PK
    text node_id PK
    uuid reference_id PK
    text locator
  }
  document_template_migrations {
    uuid id PK
    uuid document_id FK
    uuid from_version_id FK
    uuid to_version_id FK
    uuid revision_before_id FK
    uuid revision_after_id FK
    uuid migrated_by FK
    timestamptz migrated_at
  }
```

Catatan:
- `content_json` mengikuti `packages/schemas/document.schema.json` dan divalidasi di API sebelum disimpan.
- `asset_id` dan `reference_ids` di dalam JSON adalah UUID baris `document_assets` dan `bib_references`. Foreign key tidak bisa dibuat dari dalam JSONB, jadi service memvalidasinya saat simpan. Indeks `document_citations` dibangun ulang tiap autosave untuk dua hal: mencegah penghapusan referensi yang masih dikutip, dan menjawab "dikutip di mana saja".
- Autosave (ADR-009) dilakukan dengan `UPDATE documents SET content_json=…, head_version=head_version+1 WHERE id=… AND head_version=:base`. Kalau 0 baris yang berubah, API mengembalikan 409.
- `document_revisions` dibuat saat render diminta, secara periodik, saat simpan manual, dan saat migrasi template. Revisi tidak dibuat tiap autosave.

**Penyesuaian saat implementasi M4a (v0.4):**
- `revision_reason` mendapat nilai `restore`: snapshot keadaan **sebelum** sebuah revisi dipulihkan, sehingga pemulihan bisa dibatalkan.
- Revisi dideduplikasi: kalau isi head sama dengan revisi terakhir (SHA-256 kanonik), revisi baru tidak dibuat. Nomor revisi dibuat berurutan dengan mengunci baris dokumen (`SELECT … FOR UPDATE`).
- `document_assets.id` = `asset_id` di JSON. Aset dihapus secara *soft delete*, karena revisi lama mungkin masih merujuknya. Aset yang masih dipakai di head tidak bisa dihapus.
- `document_citations.node_id` = id block terdekat yang memuat sitasi (node `citation` sendiri tidak punya id).
- Trigger C5 aktif pada `INSERT` dan `UPDATE OF template_version_id`. Trigger C7 aktif untuk `document_revisions`.

### 3.4 Rendering, file, audit

```mermaid
erDiagram
  documents ||--o{ render_jobs : requests
  document_revisions ||--o{ render_jobs : "dirender"
  template_versions ||--o{ render_jobs : "dengan"
  render_jobs ||--o| render_outputs : produces
  stored_files ||--o| render_outputs : pdf
  stored_files ||--o| render_outputs : "log internal"
  users ||--o{ audit_logs : acts

  render_jobs {
    uuid id PK
    uuid document_id FK
    uuid revision_id FK
    uuid template_version_id FK
    render_kind kind
    job_status status
    char64 cache_key
    text engine
    int attempt
    text error_code "nullable"
    text error_node_id "nullable"
    text worker_id
    uuid requested_by FK
    timestamptz requested_at
    timestamptz started_at
    timestamptz finished_at
  }
  render_outputs {
    uuid id PK
    uuid render_job_id FK "unik"
    uuid pdf_file_id FK
    uuid log_file_id FK
    char64 cache_key
    int page_count
    text renderer_version "tag image Docker"
    text engine
    timestamptz created_at
    timestamptz expires_at "preview: retensi pendek"
  }
  stored_files {
    uuid id PK
    text bucket
    text storage_key UK
    file_purpose purpose
    text mime_type
    bigint size_bytes
    char64 sha256
    text original_filename
    uuid uploaded_by FK
    timestamptz created_at
  }
  audit_logs {
    bigint id PK
    uuid actor_id FK "nullable: sistem"
    text action
    text entity_type
    uuid entity_id
    jsonb metadata
    inet ip
    timestamptz created_at
  }
```

Catatan:
- `cache_key = sha256(isi revisi + resolved_config + versi layout pack + versi image renderer)`, sesuai desain §6.7. Sebelum membuat job baru, API mencari `render_outputs` dengan `cache_key` yang sama dan belum kedaluwarsa. PDF dari PoC sudah terbukti byte-identik, jadi cache ini sah.
- **M5a:** `render_jobs.error_message` (pesan aman untuk pengguna) ditambahkan di samping `error_code`. Cache dicari per dokumen; hasil `preview` kedaluwarsa (default 24 jam), sedangkan `export` yang memakai hasil yang sama mengubahnya menjadi permanen (`expires_at = NULL`). Kunci cache juga memuat referensi yang dikutip dan checksum aset serta logo.
- `error_node_id` diisi dari pemetaan error compiler ke node (`% node:<id>` di PoC), supaya editor bisa menyorot bagian yang bermasalah.

---

### 3.5 Pilot (M7a, migrasi 0008)

`feedback`: id, user_id → users (SET NULL), document_id → documents (SET NULL), category (`feedback_category`: bug/suggestion/question), message (1–4000 karakter, CHECK), page_path, context JSONB (user agent, ringkasan job render), status (`feedback_status`: new/in_progress/resolved/dismissed), admin_note, handled_by → users (SET NULL), created_at, updated_at. Indeks `(status, created_at DESC)`.

Indeks parsial `ix_audit_logs_rate` pada `audit_logs (action, created_at DESC)` untuk `auth.login_failed`, `user.registered`, `feedback.created`; dipakai pembatasan laju.

### 3.6 Pemulihan akun (M8a, migrasi 0009)

`password_reset_tokens`: id = sha256(token) (token mentah hanya di email), user_id → users (CASCADE), expires_at, used_at, requested_ip, created_at. Indeks `user_id`. `users.must_change_password` boolean (bawaan false; true setelah reset oleh admin). `ix_audit_logs_rate` mencakup `auth.password_reset_requested` (0009) dan `references.doi_lookup` (0010).

### 3.7 Ekstraksi otomatis pedoman (R1a, migrasi 0011)

`guideline_sources`: id, guideline_id → guidelines (CASCADE), position (unik per pedoman; = `source_file_index` hasil ekstraksi), kind (`source_kind`: guideline_pdf/template_pdf/template_docx), file_id → stored_files (RESTRICT), page_count, scanned_pages, created_at.

`extraction_runs`: id, guideline_id → guidelines (CASCADE), status (`job_status`), document_type, variant, model, request_id, input_tokens, output_tokens, cost_usd (≥ 0), summary JSONB, template_version_id → template_versions (SET NULL), error_code, error_message, requested_by → users, requested_at, started_at, finished_at. Indeks `(guideline_id, requested_at DESC)`.

`guideline_rules` + `source_file_id` → stored_files (SET NULL) dan `quote_check` (verified/page_corrected/unverifiable/not_found/document_style). `extraction_method` + nilai `document_style`.

## 4. Enum

| Enum | Nilai |
|---|---|
| `degree_level` | `D3`, `S1`, `S2`, `S3` |
| `user_status` | `pending`, `active`, `disabled` |
| `app_role` | `student`, `reviewer`, `template_admin`, `template_approver`, `super_admin` |
| `scope_type` | `global`, `university`, `faculty`, `study_program` |
| `guideline_status` | `draft`, `active`, `superseded`, `archived` |
| `extraction_method` | `manual`, `ai_assisted` |
| `rule_status` | `unknown`, `extracted`, `verified`, `approved`, `deprecated`, `dummy` (sama dengan template schema) |
| `issue_status` | `open`, `provisional`, `resolved` |
| `template_status` | `active`, `archived` |
| `version_status` | `draft`, `in_review`, `published`, `archived` |
| `approval_decision` | `approve`, `request_changes`, `reject` |
| `document_status` | `active`, `archived` |
| `revision_reason` | `render`, `periodic`, `manual`, `migration` |
| `reference_type` | `article`, `book`, `inproceedings`, `thesis`, `online`, `report` (sama dengan reference schema) |
| `render_kind` | `preview`, `export` |
| `job_status` | `queued`, `running`, `succeeded`, `failed`, `cancelled` |
| `file_purpose` | `guideline`, `document_asset`, `institution_asset`, `render_pdf`, `render_log` |

Enum diimplementasikan sebagai tipe `ENUM` PostgreSQL untuk nilai yang stabil. Kalau sering berubah, alternatifnya kolom `text` + `CHECK`. Keputusan per enum diambil saat migrasi M2.

---

## 5. Constraint & aturan integritas penting

| # | Aturan | Implementasi |
|---|---|---|
| C1 | Versi template `published`/`archived` tidak dapat diubah isinya | Trigger `BEFORE UPDATE` pada `template_versions`: tolak perubahan `structure_json`, `resolved_config_json`, `layout_pack_*`, `registry_version` bila `OLD.status <> 'draft'`. Transisi yang diizinkan hanya `published → archived` |
| C2 | Nilai aturan versi non-draft tidak dapat diubah | Trigger `BEFORE INSERT/UPDATE/DELETE` pada `template_version_rules` yang memeriksa status versi induk |
| C3 | Publish hanya jika semua rule wajib `approved`, bernilai, dan punya provenance | Service `publish_blockers()` (sudah ada di PoC), plus `CHECK (status <> 'published' OR (resolved_config_json IS NOT NULL AND published_at IS NOT NULL))` |
| C4 | Template dummy tidak bisa dipublikasikan di production | Service (`publish_blockers`). Dalam praktik template dummy tidak pernah terbit di environment mana pun, karena aturannya berstatus `dummy`, bukan `approved` |
| C5 | Dokumen hanya boleh mengunci versi `published` | Trigger `BEFORE INSERT OR UPDATE OF template_version_id` pada `documents` |
| C6 | Ganti versi template hanya lewat migrasi eksplisit | `template_version_id` hanya diubah service migrasi, yang selalu menulis `document_template_migrations` |
| C7 | Revisi dokumen dan audit log *append-only* | Trigger menolak `UPDATE`/`DELETE`, ditambah `REVOKE UPDATE, DELETE` untuk role aplikasi |
| C8 | `verified`/`approved` wajib punya verifikator | `CHECK (status NOT IN ('verified','approved') OR verified_by IS NOT NULL)`; untuk `approved` juga `approved_by` |
| C9 | Approver tidak boleh pembuat versi | Service; opsional trigger membandingkan `template_approvals.reviewer_id` dengan `template_versions.created_by` |
| C10 | `scope_id` konsisten dengan `scope_type` | `CHECK ((scope_type = 'global') = (scope_id IS NULL))`. FK polimorfik divalidasi service |
| C11 | Satu nilai per rule per versi | `UNIQUE (template_version_id, rule_key)` |
| C12 | Nomor revisi berurutan per dokumen | `UNIQUE (document_id, revision_no)` |
| C13 | Satu peran aktif unik | `UNIQUE (user_id, role, scope_type, scope_id) WHERE revoked_at IS NULL` (partial index) |

---

## 6. Indeks

| Tabel | Indeks | Untuk |
|---|---|---|
| `documents` | `(owner_id, updated_at DESC) WHERE deleted_at IS NULL` | Dashboard dokumen |
| `documents` | `(template_version_id)` | Dampak versi template |
| `document_revisions` | `(document_id, revision_no DESC)` | Riwayat |
| `document_citations` | `(reference_id)` | Cegah hapus referensi yang dikutip |
| `template_versions` | `(template_id, status)`; `UNIQUE (template_id, version)` | Daftar template published |
| `templates` | `(scope_type, scope_id, document_type_id)` | Pemilihan template per prodi |
| `guideline_rules` | `(guideline_id, rule_key)`; `UNIQUE (code)` | Inventaris aturan |
| `template_version_rules` | `(guideline_rule_id)` | "Aturan pedoman ini dipakai di template mana?" |
| `render_jobs` | `(status, requested_at) WHERE status IN ('queued','running')`; `(document_id, requested_at DESC)` | Antrean & status |
| `render_outputs` | `(cache_key) WHERE expires_at IS NULL OR expires_at > now()`* | Cache render |
| `bib_references` | `(owner_id) WHERE deleted_at IS NULL`; `UNIQUE (owner_id, lower(doi)) WHERE doi IS NOT NULL` | Pustaka pengguna |
| `audit_logs` | `(entity_type, entity_id, created_at DESC)` | Jejak audit |

\* `now()` tidak boleh dipakai di partial index. Implementasinya indeks biasa `(cache_key, expires_at)`.

Indeks GIN pada JSONB **tidak** dibuat di awal. Query yang sering dipakai sudah ditangani kolom relasional; GIN ditambahkan hanya kalau muncul kebutuhan pencarian isi.

---

## 7. Pemetaan dari PoC

| Artefak PoC | Tabel/kolom |
|---|---|
| `template-*.json` → `template` | `templates` + `template_versions` (kolom identitas, `layout_pack_*`, `is_dummy`) |
| `template-*.json` → `rules[key]` | `template_version_rules` (satu baris per key; `source.guideline_rule_id` → `guideline_rule_id`, `source.note` → `note`) |
| `template-*.json` → `structure` | `template_versions.structure_json` |
| Hasil resolusi saat publish (ADR-005) | `template_versions.resolved_config_json` + `resolution_trace_json` |
| `docs/04` tabel aturan + `build_fmipa_template.py` | `guidelines` (FMIPA-USK-2024) + `guideline_rules` (85 baris, `extracted`, `ai_assisted`) |
| `docs/04` §3 (K1–K13) | `guideline_issues` (status `provisional`, keputusan PO 2026-12-04) |
| `document*.json` | `documents.content_json`; `metadata.title` → `documents.title` |
| `references*.json` | `bib_references` |
| `assets/ASSET-001.png` | `stored_files` + `document_assets` |
| `RenderResult` / `RenderError` | `render_jobs` + `render_outputs` |

Skrip seed M3 dapat langsung memuat pedoman FMIPA dan template draft dari artefak di atas.

---

## 8. Urutan migrasi (Alembic)

| Migrasi | Milestone | Isi |
|---|---|---|
| 0001 | M2 | Enum dasar (tanpa extension; UUID dibuat aplikasi), `universities`, `faculties`, `departments`, `study_programs`, `document_types` |
| 0002 | M2 | `users`, `sessions`, `role_assignments`, `audit_logs` (+ trigger append-only) |
| 0003 | M2 | `stored_files` |
| 0004 | M3 | `guidelines`, `guideline_rules`, `guideline_issues`, `institution_assets` |
| 0005 | M3 | `templates`, `template_versions`, `template_version_rules`, `template_version_extends`, `template_approvals` + trigger C1/C2 |
| 0006 | M4 | `documents`, `document_revisions`, `document_assets`, `bib_references`, `document_citations`, `document_template_migrations` + trigger C5/C7 |
| 0007 | M5 | `render_jobs`, `render_outputs` |

Seed data (bukan migrasi): USK → FMIPA → departemen/prodi, jenis dokumen, pedoman FMIPA 2024 dan template draft-nya. Semua akun dan data contoh ditandai DUMMY.

---

## 9. Keputusan terbuka

| Topik | Pilihan | Rekomendasi |
|---|---|---|
| Daftar prodi & departemen FMIPA | Perlu data resmi | Seed hanya prodi pilot dulu |
| SSO USK | Ada / tidak | Kolom `external_provider/subject` sudah disiapkan |
| Retensi PDF preview | mis. 7 hari | `render_outputs.expires_at` + job pembersih |
| Hapus dokumen | Soft delete lalu purge setelah N hari | 30 hari |
| Data pribadi (NPM, TTL, NIP di metadata) | Akses hanya pemilik + peran berwenang | Enkripsi tingkat disk; tidak dicatat di log render |
| Kolaborasi / pembimbing melihat dokumen | Pasca-MVP | Tabel `document_shares` nanti, tanpa mengubah tabel inti |
