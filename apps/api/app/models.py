"""Mengimpor semua model agar terdaftar di Base.metadata (dipakai Alembic dan test)."""

from app.modules.access.models import RoleAssignment
from app.modules.audit.models import AuditLog
from app.modules.auth.models import User, UserSession
from app.modules.files.models import StoredFile
from app.modules.org.models import Department, DocumentType, Faculty, StudyProgram, University

__all__ = ["AuditLog", "Department", "DocumentType", "Faculty", "RoleAssignment", "StoredFile",
           "StudyProgram", "University", "User", "UserSession"]
