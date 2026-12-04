# Desain Teknis — USK Academic Writer

| | |
|---|---|
| Status | **Disetujui** (v0.1); ADR-007 menunggu keputusan |
| Versi | 0.1 |
| Tanggal | 2026-12-04 |
| Cakupan | Arsitektur MVP (M1–M6) |

> Dokumen ini **tidak** menetapkan nilai format USK. Semua nilai format pada contoh adalah **DUMMY** dan ditandai demikian.

---

## 1. Tujuan desain

1. Memisahkan tegas **Template Schema**, **Document Schema**, dan **Rendering Engine** (PRD §7.1).
2. Menjamin perubahan aturan format cukup lewat **konfigurasi**, tanpa mengubah kode generator.
3. Menjamin **template version immutable** dan dokumen terkunci pada versinya.
4. Menjamin setiap nilai aturan punya **provenance** sampai ke halaman pedoman.
5. Menjalankan LaTeX secara **aman dan terisolasi**.
6. Tetap sederhana: **modular monolith + satu render worker**.

---

## 2. Arsitektur sistem

```mermaid
flowchart LR
  U[Browser<br/>Mahasiswa / Admin] --> W[apps/web<br/>Next.js + Tiptap]
  W -->|REST JSON + cookie session| A[apps/api<br/>FastAPI modular monolith]
  A --> P[(PostgreSQL<br/>relasional + JSONB)]
  A --> S[(Object storage<br/>MinIO / S3)]
  A -->|enqueue job| R[(Redis)]
  R --> K[services/renderer<br/>Celery worker + TeX Live]
  K -->|baca snapshot| P
  K -->|tulis PDF + log aman| S
  K -. network: none .- X((internet))
```

| Komponen | Teknologi | Tanggung jawab | Tidak boleh |
|---|---|---|---|
| `apps/web` | Next.js, TypeScript, Tailwind, Tiptap | UI dashboard, editor, preview PDF, admin TMS | Menghasilkan LaTeX; menjadi sumber kebenaran validasi |
| `apps/api` | FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 | Auth, RBAC, CRUD, validasi schema, resolusi template, orkestrasi render | Menjalankan compiler LaTeX |
| `services/renderer` | Python, Celery, Jinja2, TeX Live (LuaLaTeX + Biber) | Normalisasi → IR → LaTeX → PDF | Akses jaringan; akses DB tulis selain status job |
| PostgreSQL | 16 | Data relasional + JSONB | — |
| Redis | 7 | Broker antrean render | Menyimpan data permanen |
| MinIO/S3 | — | Pedoman, aset gambar, PDF, log render | — |

### 2.1 Modul di dalam `apps/api` (modular monolith)

Setiap modul punya `router`, `service`, `models`, `schemas`. Modul hanya memanggil modul lain lewat `service` publiknya, bukan tabel langsung.

| Modul | Isi |
|---|---|
| `auth` | Registrasi, login, sesi, profil |
| `access` | Role & scope (RBAC), policy otorisasi |
| `org` | Universitas, fakultas, prodi, jenis dokumen |
| `guidelines` | File pedoman, aturan hasil ekstraksi, provenance, verifikasi |
| `templates` | Template, versi, resolusi inheritance, workflow publikasi |
| `documents` | Dokumen, revisi, autosave, binding versi template |
| `assets` | Upload & sanitasi gambar |
| `references` | Metadata bibliografi, sitasi |
| `rendering` | Render job, cache, status, output |
| `audit` | Audit log |

---

## 3. Tiga kontrak inti

```mermaid
flowchart LR
  G[Pedoman resmi<br/>PDF] -->|ekstraksi + verifikasi manusia| GR[guideline_rules<br/>provenance]
  GR -->|dirujuk| TV[Template Version<br/>config + structure<br/>IMMUTABLE]
  D[Document JSON<br/>terikat template_version_id] --> RE
  TV --> RE[Rendering Engine]
  RE --> PDF[PDF]
```

Ketiganya didefinisikan sebagai **JSON Schema** di `packages/schemas/` (sumber kebenaran tunggal). Dari sana di-*generate*:
- model Pydantic untuk API & renderer (`datamodel-code-generator`),
- tipe TypeScript untuk frontend (`json-schema-to-typescript`).

Setiap schema punya `schema_version` (semver) agar migrasi data eksplisit.

---

## 4. Template Schema

### 4.1 Rule Key Registry

Generator hanya mengenal **rule key yang terdaftar** di registry (`packages/schemas/rule-registry.json`). Registry mendefinisikan tipe, satuan yang diizinkan, dan apakah wajib untuk publikasi. Registry ini **bukan** nilai USK — hanya daftar parameter yang bisa diatur.

```json
{
  "page.paper_size":        { "type": "enum", "values": ["A4", "letter", "F4", "custom"], "required": true },
  "page.margin_top":        { "type": "length", "units": ["cm", "mm"], "required": true },
  "typography.font_family": { "type": "font_ref", "required": true },
  "typography.font_size":   { "type": "length", "units": ["pt"], "required": true },
  "typography.line_spacing":{ "type": "number", "min": 1, "max": 3, "required": true },
  "paragraph.alignment":    { "type": "enum", "values": ["justify", "left"], "required": true },
  "heading.numbering":      { "type": "numbering_scheme", "required": true },
  "citation.style":         { "type": "citation_style_ref", "required": false }
}
```

Daftar awal mengikuti sheet *Template Rules* di workbook. Menambah parameter baru = menambah entri registry + dukungan di layout pack (lihat §6.3); ini perubahan kode yang disengaja dan direview, berbeda dengan mengubah **nilai**.

### 4.2 Nilai aturan + provenance

Setiap nilai di template version adalah objek, bukan angka telanjang:

```json
"page.margin_left": {
  "value": { "amount": 4, "unit": "cm" },
  "status": "approved",
  "source": {
    "guideline_rule_id": "gr_01H...",
    "inherited_from": null
  }
}
```

- `value: null` = **unknown**. Template **tidak dapat dipublikasikan** jika ada rule `required` yang `null` atau statusnya bukan `approved`.
- Data DUMMY memakai `"status": "dummy"` dan flag `is_dummy: true` pada template. Di environment `production`, template dummy **ditolak saat publish**.

### 4.3 Struktur dokumen (template structure)

```json
"structure": [
  { "key": "cover",        "kind": "generated", "source": "metadata", "required": true },
  { "key": "abstract_id",  "kind": "editable",  "title_rule": "structure.abstract_id.title", "required": true },
  { "key": "toc",          "kind": "generated", "source": "toc",      "required": true },
  { "key": "chapter",      "kind": "editable",  "repeatable": true, "min": 1, "max": null },
  { "key": "bibliography", "kind": "generated", "source": "references" },
  { "key": "appendix",     "kind": "editable",  "repeatable": true, "required": false }
]
```

- `generated`: dibuat sistem (sampul dari metadata, daftar isi, daftar pustaka) — mahasiswa tidak mengedit langsung.
- `editable`: section yang diisi lewat editor.
- Isi, urutan, dan jumlah section prodi pilot **menunggu pedoman**; contoh di atas hanya ilustrasi bentuk data.

### 4.4 Inheritance universitas → fakultas → prodi (FR-019)

Desain yang dipilih: **resolusi saat publish, hasil dibekukan**.

1. Template level universitas/fakultas adalah *base template* biasa (punya versi sendiri).
2. Versi template prodi mendeklarasikan `extends: [<base_version_id>, ...]` yang **dipin** ke versi tertentu.
3. Override di prodi harus eksplisit (`override: true` + alasan + sumber).
4. Saat publish, API menghasilkan `resolved_config_json` + `resolution_trace` (asal tiap nilai), lalu menyimpannya di versi tersebut. Setelah itu tidak berubah.
5. Base template yang terbit versi baru **tidak** memengaruhi template prodi sampai admin membuat versi prodi baru secara sadar.

Renderer **hanya membaca `resolved_config_json`** — tidak pernah melakukan resolusi sendiri.

### 4.5 Workflow & immutability

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> in_review: submit-review
  in_review --> draft: request changes
  in_review --> published: approve + publish
  published --> archived
  archived --> [*]
```

- Hanya `draft` yang bisa diedit. `published` diproteksi di level service **dan** database (trigger yang menolak UPDATE pada kolom config jika status ≠ draft).
- Mengubah template published = membuat versi baru (copy dari versi lama → draft).
- Dokumen yang ada tetap di versi lama. Migrasi ke versi baru = aksi eksplisit pengguna, dengan pratinjau perbedaan (fase setelah MVP inti).

---

## 5. Document Schema

### 5.1 Prinsip

- Bentuk mengikuti **ProseMirror JSON** (format native Tiptap) agar konversi editor ↔ penyimpanan tidak lossy.
- Tidak ada node "raw LaTeX" atau "raw HTML". Satu-satunya input bernuansa LaTeX adalah isi `equation`, yang divalidasi dengan **allowlist perintah matematika**.
- Setiap block node punya `id` stabil (nanoid) — untuk autosave, cross-reference, sitasi, dan pemetaan error render ke node.
- Nomor bab, gambar, tabel, persamaan **tidak disimpan** — dihitung renderer.

### 5.2 Bentuk dokumen

```json
{
  "schema_version": "1.0.0",
  "template_version_id": "tv_01H...",
  "metadata": { "title": "...", "author": "...", "student_id": "...", "supervisors": [] },
  "sections": [
    {
      "id": "sec_a1",
      "section_key": "chapter",
      "title": "Pendahuluan",
      "content": { "type": "doc", "content": [ /* block nodes */ ] }
    }
  ]
}
```

`sections[].section_key` harus ada di `structure` template version yang terikat; validator memeriksa section wajib, urutan, dan `min/max`.

### 5.3 Node MVP

| Node | Jenis | Atribut penting |
|---|---|---|
| `heading` | block | `id`, `level` (1–3 relatif terhadap section) |
| `paragraph` | block | `id` |
| `bullet_list` / `ordered_list` / `list_item` | block | `id` |
| `table` / `table_row` / `table_cell` | block | `id`, `caption`, `header_row`, `colspan`, `rowspan` |
| `figure` | block | `id`, `asset_id`, `caption`, `width_ratio` (0.1–1.0) |
| `equation` | block | `id`, `latex_math` (allowlist), `numbered` |
| `blockquote` | block | `id` |
| `page_break` | block | `id` |
| `text` | inline | `text`, `marks: bold, italic, underline, superscript, subscript` |
| `citation` | inline | `reference_ids[]`, `locator` |
| `cross_ref` | inline | `target_id` (figure/table/equation/heading) |
| `footnote` | inline | `content` (inline saja) |

Validasi berlapis: frontend (UX cepat) → **API (wajib, sumber kebenaran)** → renderer (defensif, menolak node tak dikenal).

### 5.4 Autosave & revisi

- Kolom `documents.content_json` = **head** (konten terkini) + `documents.head_version` (integer).
- Autosave: `PATCH /documents/{id}` dengan `base_version`; debounce ±2 detik setelah berhenti mengetik, retry exponential backoff, status di UI (*Menyimpan… / Tersimpan / Gagal, mencoba lagi*).
- Konflik (tab lain menyimpan lebih dulu) → `409 Conflict` + konten server; UI menawarkan pilih versi. Tidak ada merge otomatis di MVP.
- `document_revisions` dibuat **saat render diminta** dan periodik (mis. tiap 10 menit aktif), bukan tiap autosave. Render selalu merujuk `revision_id` → hasil reproducible.
- Draft lokal di `IndexedDB` sebagai cadangan jika jaringan putus.

---

## 6. Rendering Engine

### 6.1 Pipeline

```mermaid
flowchart LR
  J[Render job<br/>revision_id + template_version_id] --> L[Load snapshot<br/>immutable]
  L --> V[Validate<br/>schema + structure]
  V --> N[Normalize → IR<br/>penomoran, label, sitasi]
  N --> G[Generate .tex + .bib<br/>Jinja2 layout pack]
  G --> C[Compile sandbox<br/>lualatex → biber → lualatex ×2]
  C --> Q[Post-check<br/>ukuran halaman, jumlah halaman, font]
  Q --> O[Simpan PDF + log aman]
```

### 6.2 Intermediate Representation (IR)

IR adalah daftar blok datar dengan label stabil (mis. label `fig:fig_x9`). **Catatan PoC:** penomoran saat ini dilakukan counter LaTeX, bukan IR; apakah IR juga menghitung nomor untuk ditampilkan di editor diputuskan di M4 (lihat `03-poc-report.md` §3.4).

### 6.3 Layout pack: kunci “ubah konfigurasi tanpa ubah kode”

- **Kode generator** (Python) hanya memetakan node IR → *macro* LaTeX semantik, mis. `\uskFigure{path}{caption}{label}`. Tidak ada angka margin/font/spasi di kode.
- **Layout pack** (`services/renderer/layout_packs/<nama>/`) berisi template Jinja2 preamble yang mengubah `resolved_config_json` menjadi pengaturan LaTeX (`geometry`, `fontspec`, `setspace`, `titlesec`, `caption`, `biblatex`).
- Template version menyimpan `renderer.layout_pack` + versinya.
- **Uji penerimaan wajib (PoC M1):** dua config DUMMY berbeda → dua PDF dengan margin/font/spasi berbeda, hash kode generator & layout pack sama.

### 6.4 Escaping & sanitasi

- Semua teks melewati satu fungsi `escape_tex()` (karakter `\ { } $ & # ^ _ % ~` dan Unicode kontrol). Diuji dengan fuzzing (Hypothesis).
- `equation.latex_math`: di-parse token, hanya perintah di allowlist (`\frac`, `\sum`, `\alpha`, …) yang lolos. Ditolak: `\input`, `\include`, `\write`, `\read`, `\openin`, `\catcode`, `\def`, `\csname`, `\directlua`, dll.
- Gambar: divalidasi magic bytes, di-*re-encode* dengan Pillow (PNG/JPEG), metadata dibuang, batas ukuran & dimensi, diberi nama acak di workdir.

### 6.5 Sandbox compiler

| Kontrol | Nilai/cara |
|---|---|
| Isolasi | Container terpisah, user non-root, root FS read-only, hanya `/work` (tmpfs) yang writable |
| Jaringan | Worker hanya di jaringan Docker `internal: true` (Redis, PostgreSQL, S3), tanpa akses internet. Kompilasi tidak dipisah ke container `network_mode: none` tersendiri; lihat laporan M5a |
| Shell escape | `-no-shell-escape`; `shell_escape=f` di `texmf.cnf` |
| Akses file TeX | `openin_any=r` (baca: tolak file tersembunyi; `p` memblokir data Unicode luaotfload di Linux), `openout_any=p` (tulis: paranoid) |
| Lua | Tidak mengizinkan `\directlua` dari input pengguna (allowlist §6.4) |
| Batas | CPU, memori, PID, waktu (dikonfigurasi; nilai awal ditentukan saat PoC) |
| Output | Batas jumlah halaman & ukuran PDF |
| Paket | TeX Live dibangun dari daftar paket allowlist; tanpa auto-install |
| Log | Log mentah disimpan internal; pengguna hanya melihat pesan yang dipetakan (§6.6) |

### 6.6 Status job & error

- Status: `queued → running → succeeded | failed | cancelled`, plus `timeout` sebagai `error_code`.
- Error LaTeX dipetakan ke kode ramah pengguna (`IMAGE_INVALID`, `EQUATION_INVALID`, `RENDER_TIMEOUT`, `DOCUMENT_TOO_LARGE`, `INTERNAL`) dan bila mungkin ke `node_id` (generator menyisipkan penanda sumber).
- Retry otomatis hanya untuk error infrastruktur, bukan error konten.

### 6.7 Determinisme & cache

- Output `.tex` byte-identik untuk input sama (urutan key stabil, tanpa timestamp, `SOURCE_DATE_EPOCH` tetap).
- `cache_key = sha256(revision content + resolved_config + layout_pack version + renderer image version)`; jika ada, PDF lama dipakai ulang.
- Versi image renderer (TeX Live + font) dicatat di `render_outputs`.

---

## 7. Data model

> Desain rinci (kolom, tipe, constraint, indeks, urutan migrasi): **`docs/06-erd-database.md`**. Bagian ini ringkasan awal.

Mengikuti sheet *Data Model*, dengan penyesuaian berikut:

| Perubahan | Alasan |
|---|---|
| + `role_assignments (user_id, role, scope_type, scope_id)` | Admin template dibatasi per fakultas/prodi |
| `templates.scope_type/scope_id` menggantikan `study_program_id` saja | Mendukung base template universitas/fakultas |
| `template_versions`: + `extends_json`, `resolved_config_json`, `resolution_trace_json`, `layout_pack`, `is_dummy`, `schema_version` | Inheritance & immutability |
| `guideline_rules`: + `confidence`, `verified_at`, `status` (unknown/extracted/verified/approved/deprecated) | Provenance lengkap (PRD §6.3) |
| `documents`: + `content_json`, `head_version`, `schema_version` | Autosave head + optimistic concurrency |
| `render_jobs`: + `template_version_id`, `cache_key`, `kind` (preview/export) | Reproducibility & cache |
| `render_outputs`: + `renderer_version` | Audit hasil render |
| `references` → `bib_references` | `references` adalah kata kunci SQL |

```mermaid
erDiagram
  universities ||--o{ faculties : has
  faculties ||--o{ study_programs : has
  guidelines ||--o{ guideline_rules : contains
  templates ||--o{ template_versions : versions
  template_versions ||--o{ template_approvals : reviewed_by
  guideline_rules ||--o{ template_versions : "cited by (via config)"
  users ||--o{ role_assignments : has
  users ||--o{ documents : owns
  template_versions ||--o{ documents : "pinned by"
  documents ||--o{ document_revisions : snapshots
  documents ||--o{ document_assets : uses
  documents ||--o{ document_citations : cites
  bib_references ||--o{ document_citations : referenced
  document_revisions ||--o{ render_jobs : rendered_as
  render_jobs ||--o| render_outputs : produces
```

Prinsip: identitas, relasi, status, kepemilikan, audit → kolom relasional. Config template & konten dokumen → JSONB.

---

## 8. Keamanan & otorisasi

| Role | Kemampuan |
|---|---|
| `student` | CRUD dokumen milik sendiri; lihat template published |
| `reviewer` | (pasca-MVP) baca dokumen yang dibagikan |
| `template_admin` (berscope) | Kelola pedoman, aturan, template dalam scope-nya; submit review |
| `template_approver` (berscope) | Verifikasi aturan, approve/publish versi |
| `super_admin` | Kelola org, user, role, konfigurasi, audit |

- Pemisahan admin vs approver: pembuat versi **tidak boleh** meng-approve versinya sendiri.
- Sesi: cookie `HttpOnly; Secure; SameSite=Lax` + CSRF token; password di-hash Argon2. SSO USK sebagai opsi (keputusan terbuka).
- Setiap endpoint dokumen memeriksa kepemilikan di service layer; dites eksplisit.
- Audit log untuk: perubahan aturan, transisi status template, publish, perubahan role.

---

## 9. API (penyesuaian dari PRD §10)

Tambahan/penyesuaian terhadap daftar di PRD:

| Method | Endpoint | Catatan |
|---|---|---|
| PATCH | `/api/v1/documents/{id}` | Wajib `base_version`; 409 bila konflik |
| GET | `/api/v1/documents/{id}/validation` | Hasil validasi struktur terhadap template |
| POST | `/api/v1/documents/{id}/assets` | Upload gambar (multipart, tersanitasi) |
| GET | `/api/v1/render-jobs/{id}/pdf` | URL bertanda tangan (signed URL) berumur pendek |
| GET/POST | `/api/v1/admin/guidelines/{id}/rules` | Aturan + provenance |
| POST | `/api/v1/admin/guideline-rules/{id}/verify` | Ubah status verifikasi, catat reviewer & waktu |
| GET | `/api/v1/admin/template-versions/{id}/resolved` | Pratinjau hasil resolusi inheritance |

Semua respons error memakai bentuk tetap: `{ "error": { "code", "message", "details" } }`. OpenAPI di-*generate* otomatis oleh FastAPI.

---

## 10. Strategi pengujian

| Lapisan | Yang dites | Alat |
|---|---|---|
| Schema | Dokumen/template valid & tidak valid, kompatibilitas versi | pytest + jsonschema |
| Escaping | Fuzzing teks arbitrer tidak pernah menghasilkan LaTeX yang keluar dari konteks | Hypothesis |
| Template resolution | Inheritance, override eksplisit, gating publish | pytest |
| Immutability | UPDATE pada versi published gagal (service & DB trigger) | pytest + Postgres test container |
| Generator | Snapshot `.tex` (golden files) deterministik | pytest |
| PDF | Ukuran halaman, jumlah halaman, font tertanam, teks ada | `pypdf` / `pdfplumber` / `pdffonts` |
| Golden document | Perbandingan visual dengan contoh resmi (M7) | diff-pdf / perbandingan raster |
| Keamanan | Payload berbahaya di equation/teks/gambar; timeout; bom halaman | pytest |
| Otorisasi | Akses lintas pemilik & lintas scope ditolak | pytest |
| Frontend | Komponen editor, konversi Tiptap ↔ schema | Vitest + Playwright |

---

## 11. Struktur repository

```
usk-academic-writer/
├── docs/
│   ├── 01-discovery-checklist.md
│   ├── 02-technical-design.md
│   ├── adr/                      # Architecture Decision Records
│   └── sources/                  # pedoman (tidak di-commit tanpa izin)
├── packages/schemas/             # JSON Schema: document, template, rule-registry
├── poc/                          # M1: JSON → LaTeX → PDF (CLI, tanpa DB)
├── apps/
│   ├── api/                      # FastAPI (M2+)
│   └── web/                      # Next.js (M2+)
├── services/renderer/            # worker + layout_packs/ (M5, berevolusi dari poc/)
├── fixtures/dummy/               # data DUMMY bertanda jelas
├── docker-compose.yml
└── .github/workflows/            # CI
```

---

## 12. Keputusan arsitektur (ringkasan ADR)

| # | Keputusan | Status |
|---|---|---|
| ADR-001 | Modular monolith + render worker terpisah | Diterima (PRD) |
| ADR-002 | JSON Schema di `packages/schemas` sebagai sumber kebenaran; generate Pydantic & TS | Diterima |
| ADR-003 | Document schema berbasis ProseMirror JSON + `sections` sesuai structure template | Diterima |
| ADR-004 | Nilai aturan sebagai objek `{value, status, source}`; null = unknown; gating publish | Diterima |
| ADR-005 | Inheritance diresolusi saat publish dan dibekukan di `resolved_config_json` | Diterima |
| ADR-006 | Generator semantik + layout pack Jinja2 (config-driven) | Diterima |
| ADR-007 | LuaLaTeX sebagai engine kandidat utama; XeLaTeX pembanding — diputuskan setelah PoC | Terbuka — PoC merekomendasikan LuaLaTeX (lihat 03-poc-report.md) |
| ADR-008 | Celery + Redis untuk antrean render | Diterima (PRD) |
| ADR-009 | Autosave head + optimistic concurrency; revisi saat render & periodik | Diterima |
| ADR-010 | Sesi cookie HttpOnly + CSRF (bukan JWT di localStorage) | Diterima |

---

## 13. Keputusan yang masih terbuka

| Topik | Butuh dari | Memengaruhi |
|---|---|---|
| Prodi pilot & pedoman resmi | Product owner (M0) | Isi rule registry final, structure, layout pack |
| Gaya sitasi | Pedoman prodi pilot | Konfigurasi biblatex |
| Font wajib & lisensinya di server | Pedoman + legal | Image renderer |
| Autentikasi: lokal vs SSO USK | Product owner / pihak USK | Modul `auth` |
| Hosting & object storage | Product owner | M8 deployment |
| Docker di mesin development | Developer | Isolasi compiler sejak M1/M2 |
| Batas sumber daya render (waktu, memori, halaman) | Hasil PoC | Konfigurasi sandbox |

---

## 14. Langkah berikutnya (setelah dokumen ini disetujui)

1. Tulis ADR-002 s.d. ADR-010 sebagai file terpisah di `docs/adr/`.
2. Draf `packages/schemas/` (document, template, rule-registry) — nilai format tetap `null`/DUMMY.
3. **M1 PoC** di `poc/`: CLI `render.py doc.json template.json → out.pdf` dengan dua config DUMMY + test pytest.
4. Berhenti untuk review hasil PoC.
