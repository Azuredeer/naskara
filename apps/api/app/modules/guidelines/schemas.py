import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import ExtractionMethod, GuidelineStatus, IssueStatus, RuleStatus, ScopeType


class GuidelineIn(BaseModel):
    scope_type: ScopeType
    scope_id: uuid.UUID | None = None
    code: str = Field(pattern=r"^[A-Z0-9-]{3,64}$")
    title: str = Field(min_length=1, max_length=300)
    issuer: str | None = Field(default=None, max_length=300)
    document_number: str | None = Field(default=None, max_length=200)
    issued_on: date | None = None
    effective_from: date | None = None
    page_count: int | None = Field(default=None, ge=1)
    printed_page_offset: int | None = None
    notes: str | None = Field(default=None, max_length=5000)


class GuidelinePatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    issuer: str | None = None
    document_number: str | None = None
    issued_on: date | None = None
    effective_from: date | None = None
    status: GuidelineStatus | None = None
    page_count: int | None = Field(default=None, ge=1)
    printed_page_offset: int | None = None
    notes: str | None = Field(default=None, max_length=5000)


class GuidelineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    scope_type: ScopeType
    scope_id: uuid.UUID | None
    code: str
    title: str
    issuer: str | None
    document_number: str | None
    issued_on: date | None
    effective_from: date | None
    status: GuidelineStatus
    page_count: int | None
    printed_page_offset: int | None
    notes: str | None
    file_id: uuid.UUID | None = None
    created_at: datetime


class GuidelineTemplateRef(BaseModel):
    template_id: uuid.UUID
    name: str
    version_id: uuid.UUID
    version: str
    status: str


class AuthoringProgress(BaseModel):
    """Progres menyusun template dari pedoman ini (untuk panduan langkah di halaman admin)."""
    source_count: int = 0
    required_total: int = 0      # jumlah aturan wajib di rule registry
    required_filled: int = 0     # aturan wajib yang sudah dicatat bernilai
    required_approved: int = 0   # aturan wajib yang sudah disetujui approver
    templates: list[GuidelineTemplateRef] = []


class GuidelineSummary(GuidelineOut):
    rule_counts: dict[str, int]
    open_issues: int
    progress: AuthoringProgress = AuthoringProgress()


class RuleIn(BaseModel):
    code: str | None = Field(default=None, pattern=r"^[A-Z0-9-]{3,80}$")
    rule_key: str = Field(pattern=r"^[a-z_]+(\.[a-z_]+)+$")
    candidate_value: Any = None
    source_page: int | None = Field(default=None, ge=1)
    source_quote: str | None = Field(default=None, max_length=2000)
    extraction_method: ExtractionMethod = ExtractionMethod.manual
    confidence: Decimal | None = Field(default=None, ge=0, le=1)
    note: str | None = Field(default=None, max_length=1000)
    source_file_id: uuid.UUID | None = None     # berkas sumber (harus milik pedoman ini)


class RulePatch(BaseModel):
    candidate_value: Any = None
    source_page: int | None = Field(default=None, ge=1)
    source_quote: str | None = Field(default=None, max_length=2000)
    note: str | None = Field(default=None, max_length=1000)
    source_file_id: uuid.UUID | None = None


class QuoteCheckIn(BaseModel):
    source_file_id: uuid.UUID | None = None
    page: int | None = Field(default=None, ge=1)
    quote: str | None = Field(default=None, max_length=2000)


class RuleDecisionIn(BaseModel):
    action: Literal["verify", "approve", "reject", "deprecate"]
    note: str | None = Field(default=None, max_length=1000)


class BulkDecisionIn(BaseModel):
    """Verifikasi/setujui banyak aturan sekaligus. rule_ids kosong = semua aturan pedoman yang dapat diproses."""
    action: Literal["verify", "approve"]
    rule_ids: list[uuid.UUID] | None = Field(default=None, max_length=1000)
    note: str | None = Field(default=None, max_length=1000)


class BulkSkipped(BaseModel):
    code: str
    reason: str


class BulkDecisionOut(BaseModel):
    processed: int
    skipped: list[BulkSkipped]


class RuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    guideline_id: uuid.UUID
    code: str
    rule_key: str
    candidate_value: Any
    source_page: int | None
    source_quote: str | None
    extraction_method: ExtractionMethod
    confidence: Decimal | None
    status: RuleStatus
    note: str | None
    source_file_id: uuid.UUID | None = None
    quote_check: str | None = None
    created_by: uuid.UUID | None
    verified_by: uuid.UUID | None
    verified_at: datetime | None
    approved_by: uuid.UUID | None
    approved_at: datetime | None


class IssueIn(BaseModel):
    code: str = Field(pattern=r"^[A-Za-z0-9-]{1,20}$")
    description: str = Field(min_length=1, max_length=5000)
    pages: list[int] | None = None
    location: str | None = Field(default=None, max_length=200)
    proposed_resolution: str | None = Field(default=None, max_length=5000)


class IssueDecisionIn(BaseModel):
    decision: str = Field(min_length=1, max_length=5000)
    status: Literal["provisional", "resolved"]


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    guideline_id: uuid.UUID
    code: str
    description: str
    pages: list[int] | None
    location: str | None
    proposed_resolution: str | None
    decision: str | None
    status: IssueStatus
    decided_by: uuid.UUID | None
    decided_at: datetime | None
