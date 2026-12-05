"""Mengimpor semua model agar terdaftar di Base.metadata (dipakai Alembic dan test)."""

from app.modules.access.models import RoleAssignment
from app.modules.audit.models import AuditLog
from app.modules.auth.models import PasswordResetToken, User, UserSession
from app.modules.documents.models import (
    BibReference,
    Document,
    DocumentAsset,
    DocumentCitation,
    DocumentRevision,
    DocumentTemplateMigration,
)
from app.modules.extraction.models import ExtractionRun, GuidelineSource
from app.modules.feedback.models import Feedback
from app.modules.files.models import StoredFile
from app.modules.guidelines.models import Guideline, GuidelineIssue, GuidelineRule, InstitutionAsset
from app.modules.org.models import Department, DocumentType, Faculty, StudyProgram, University
from app.modules.rendering.models import RenderJob, RenderOutput
from app.modules.templates.models import (
    Template,
    TemplateApproval,
    TemplateVersion,
    TemplateVersionExtends,
    TemplateVersionRule,
)

__all__ = [
    "AuditLog",
    "BibReference",
    "Department",
    "Document",
    "DocumentAsset",
    "DocumentCitation",
    "DocumentRevision",
    "DocumentTemplateMigration",
    "DocumentType",
    "ExtractionRun",
    "Feedback",
    "Faculty",
    "Guideline",
    "GuidelineIssue",
    "GuidelineRule",
    "GuidelineSource",
    "InstitutionAsset",
    "PasswordResetToken",
    "RenderJob",
    "RenderOutput",
    "RoleAssignment",
    "StoredFile",
    "StudyProgram",
    "Template",
    "TemplateApproval",
    "TemplateVersion",
    "TemplateVersionExtends",
    "TemplateVersionRule",
    "University",
    "User",
    "UserSession",
]
