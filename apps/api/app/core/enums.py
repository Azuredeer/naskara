"""Enum PostgreSQL (docs/06-erd-database.md §4). Tipe dibuat oleh migrasi, bukan oleh model."""

import enum

from sqlalchemy.dialects.postgresql import ENUM


class DegreeLevel(enum.StrEnum):
    D3 = "D3"
    S1 = "S1"
    S2 = "S2"
    S3 = "S3"


class UserStatus(enum.StrEnum):
    pending = "pending"
    active = "active"
    disabled = "disabled"


class AppRole(enum.StrEnum):
    student = "student"
    reviewer = "reviewer"
    template_admin = "template_admin"
    template_approver = "template_approver"
    super_admin = "super_admin"


class ScopeType(enum.StrEnum):
    global_ = "global"
    university = "university"
    faculty = "faculty"
    study_program = "study_program"


class FilePurpose(enum.StrEnum):
    guideline = "guideline"
    document_asset = "document_asset"
    institution_asset = "institution_asset"
    render_pdf = "render_pdf"
    render_log = "render_log"


def pg_enum(py_enum: type[enum.StrEnum], name: str) -> ENUM:
    return ENUM(py_enum, name=name, create_type=False, values_callable=lambda e: [m.value for m in e])


class GuidelineStatus(enum.StrEnum):
    draft = "draft"
    active = "active"
    superseded = "superseded"
    archived = "archived"


class ExtractionMethod(enum.StrEnum):
    manual = "manual"
    ai_assisted = "ai_assisted"
    document_style = "document_style"   # dibaca langsung dari style dokumen Word (tanpa AI)


class RuleStatus(enum.StrEnum):
    unknown = "unknown"
    extracted = "extracted"
    verified = "verified"
    approved = "approved"
    deprecated = "deprecated"
    dummy = "dummy"


class IssueStatus(enum.StrEnum):
    open = "open"
    provisional = "provisional"
    resolved = "resolved"


class TemplateStatus(enum.StrEnum):
    active = "active"
    archived = "archived"


class VersionStatus(enum.StrEnum):
    draft = "draft"
    in_review = "in_review"
    published = "published"
    archived = "archived"


class ApprovalDecision(enum.StrEnum):
    approve = "approve"
    request_changes = "request_changes"
    reject = "reject"


class DocumentStatus(enum.StrEnum):
    active = "active"
    archived = "archived"


class RevisionReason(enum.StrEnum):
    render = "render"
    periodic = "periodic"
    manual = "manual"
    migration = "migration"
    restore = "restore"


class ReferenceType(enum.StrEnum):
    article = "article"
    book = "book"
    inproceedings = "inproceedings"
    thesis = "thesis"
    online = "online"
    report = "report"


class RenderKind(enum.StrEnum):
    preview = "preview"
    export = "export"
    draft = "draft"     # dokumen belum lengkap: watermark DRAF, data kosong diberi penanda


class JobStatus(enum.StrEnum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"
    cancelled = "cancelled"


class FeedbackCategory(enum.StrEnum):
    bug = "bug"
    suggestion = "suggestion"
    question = "question"


class FeedbackStatus(enum.StrEnum):
    new = "new"
    in_progress = "in_progress"
    resolved = "resolved"
    dismissed = "dismissed"


class SourceKind(enum.StrEnum):
    guideline_pdf = "guideline_pdf"     # panduan/peraturan tertulis (teks atau hasil scan)
    template_pdf = "template_pdf"       # contoh halaman/template dalam PDF
    template_docx = "template_docx"     # template resmi dalam Word


class QuoteCheck(enum.StrEnum):
    verified = "verified"
    page_corrected = "page_corrected"
    unverifiable = "unverifiable"
    not_found = "not_found"
    document_style = "document_style"
