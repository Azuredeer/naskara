import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import ApprovalDecision, RuleStatus, ScopeType, TemplateStatus, VersionStatus

SEMVER = r"^\d+\.\d+\.\d+$"


class LayoutPackIn(BaseModel):
    name: str = Field(pattern=r"^[a-z0-9_]{1,40}$")
    version: str = Field(pattern=SEMVER)


class TemplateIn(BaseModel):
    code: str = Field(pattern=r"^[A-Z0-9-]{3,64}$")
    name: str = Field(min_length=1, max_length=200)
    scope_type: ScopeType
    scope_id: uuid.UUID | None = None
    document_type: str
    variant: str | None = Field(default=None, max_length=60)
    is_base: bool = False
    version: str = Field(default="0.1.0", pattern=SEMVER)
    layout_pack: LayoutPackIn
    is_dummy: bool = False
    structure: list[dict[str, Any]] | None = None


class ImportIn(BaseModel):
    scope_type: ScopeType
    scope_id: uuid.UUID | None = None
    is_base: bool = False
    snapshot: dict[str, Any]


class NewVersionIn(BaseModel):
    version: str = Field(pattern=SEMVER)
    based_on_version_id: uuid.UUID | None = None


class StructureIn(BaseModel):
    structure: list[dict[str, Any]] | None


class RuleSetIn(BaseModel):
    guideline_rule_id: uuid.UUID | None = None
    value: Any = None            # hanya untuk template DUMMY (tanpa sumber)
    override_reason: str | None = Field(default=None, max_length=1000)
    note: str | None = Field(default=None, max_length=1000)


class ExtendsItem(BaseModel):
    parent_version_id: uuid.UUID
    priority: int = 0


class ExtendsIn(BaseModel):
    parents: list[ExtendsItem]


class VersionPatch(BaseModel):
    layout_pack: LayoutPackIn | None = None
    is_dummy: bool | None = None


class ReviewIn(BaseModel):
    decision: ApprovalDecision
    notes: str | None = Field(default=None, max_length=5000)


class TemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    code: str
    name: str
    scope_type: ScopeType
    scope_id: uuid.UUID | None
    document_type_id: uuid.UUID
    variant: str | None
    is_base: bool
    status: TemplateStatus
    created_at: datetime


class VersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    template_id: uuid.UUID
    version: str
    status: VersionStatus
    schema_version: str
    registry_version: str
    layout_pack_name: str
    layout_pack_version: str
    is_dummy: bool
    content_hash: str | None
    based_on_version_id: uuid.UUID | None
    created_by: uuid.UUID | None
    created_at: datetime
    submitted_at: datetime | None
    published_by: uuid.UUID | None
    published_at: datetime | None
    archived_at: datetime | None


class TemplateDetail(TemplateOut):
    versions: list[VersionOut]


class RuleRowOut(BaseModel):
    rule_key: str
    value: Any
    status: RuleStatus
    required: bool
    guideline_rule_id: uuid.UUID | None
    guideline_rule_code: str | None
    source_page: int | None
    source_quote: str | None
    override_reason: str | None
    note: str | None


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    reviewer_id: uuid.UUID
    decision: ApprovalDecision
    notes: str | None
    decided_at: datetime


class ExtendsOut(BaseModel):
    parent_version_id: uuid.UUID
    parent_ref: str
    priority: int


class VersionDetail(BaseModel):
    template: TemplateOut
    version: VersionOut
    rules: list[RuleRowOut]
    structure: list[dict[str, Any]] | None
    options: list[dict[str, Any]] | None = None
    extends: list[ExtendsOut]
    approvals: list[ApprovalOut]


class CheckOut(BaseModel):
    renderable: bool
    publishable: bool
    render_errors: list[str]
    publish_blockers: list[str]


class PublishedTemplateOut(BaseModel):
    version_id: uuid.UUID
    template_id: uuid.UUID
    code: str
    name: str
    version: str
    document_type: str
    variant: str | None
    scope_type: ScopeType
    scope_id: uuid.UUID | None
    published_at: datetime
    content_hash: str


Action = Literal["submit", "publish", "archive"]


class FromGuidelineIn(BaseModel):
    """Template baru yang disusun manual dari sebuah pedoman (peraturan kampus/fakultas/prodi)."""
    guideline_id: uuid.UUID
    name: str = Field(min_length=1, max_length=200)
    document_type: str
    variant: str | None = Field(default=None, max_length=60)
    code: str | None = Field(default=None, pattern=r"^[A-Z0-9-]{3,64}$")
    # Cakupan template; bawaan = cakupan pedoman. Boleh lebih sempit (mis. prodi di bawah fakultas pedoman).
    scope_type: ScopeType | None = None
    scope_id: uuid.UUID | None = None
    # Mulai dari kerangka struktur template lain (mis. FMIPA). Rujukan sumbernya dihapus.
    copy_structure_from_version_id: uuid.UUID | None = None


class LinkGuidelineIn(BaseModel):
    guideline_id: uuid.UUID
    overwrite: bool = False      # False: hanya kunci yang belum bersumber; True: tautkan ulang semua kunci


class LinkResultOut(BaseModel):
    linked: list[str]
    skipped: list[str]


class FromGuidelineOut(BaseModel):
    detail: "VersionDetail"
    link: LinkResultOut
