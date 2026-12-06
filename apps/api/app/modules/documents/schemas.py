import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import DocumentStatus, RevisionReason


class DocumentCreate(BaseModel):
    template_version_id: uuid.UUID
    title: str | None = Field(default=None, max_length=500)


class DocumentSave(BaseModel):
    base_version: int = Field(ge=1)
    content: dict[str, Any]


class Progress(BaseModel):
    sections_written: int
    sections_total: int
    data_filled: int
    data_total: int
    percent: int


class DocumentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    status: DocumentStatus
    template_version_id: uuid.UUID
    template_code: str
    template_name: str
    template_version: str
    head_version: int
    created_at: datetime
    updated_at: datetime
    last_saved_at: datetime | None
    progress: Progress | None = None


class DocumentOut(DocumentSummary):
    schema_version: str
    content: dict[str, Any]


class SaveResult(BaseModel):
    head_version: int
    last_saved_at: datetime
    revision_created: bool


class RevisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    revision_no: int
    head_version: int
    reason: RevisionReason
    content_sha256: str
    created_by: uuid.UUID | None
    created_at: datetime


class RevisionDetail(RevisionOut):
    content_json: dict[str, Any]


class RestoreIn(BaseModel):
    base_version: int = Field(ge=1)


class IssueOut(BaseModel):
    severity: str  # "error" | "warning"
    message: str
    section_id: str | None = None
    node_id: str | None = None


class ValidationOut(BaseModel):
    ok: bool
    errors: list[str]
    warnings: list[str]
    issues: list[IssueOut] = []


class AssetOut(BaseModel):
    id: uuid.UUID
    width_px: int
    height_px: int
    dpi: int | None
    mime_type: str
    size_bytes: int
    original_filename: str | None
    created_at: datetime
    in_use: bool


class UpgradeIn(BaseModel):
    base_version: int
