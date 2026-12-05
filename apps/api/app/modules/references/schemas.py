import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Author(BaseModel):
    family: str | None = Field(default=None, max_length=100)
    given: str | None = Field(default=None, max_length=100)
    organization: str | None = Field(default=None, max_length=200)


class ReferenceIn(BaseModel):
    type: Literal["article", "book", "inproceedings", "thesis", "online", "report"]
    title: str = Field(min_length=1, max_length=500)
    authors: list[Author] = Field(min_length=1, max_length=50)
    year: int = Field(ge=1000, le=2200)
    container_title: str | None = Field(default=None, max_length=300)
    publisher: str | None = Field(default=None, max_length=300)
    volume: str | None = Field(default=None, max_length=20)
    issue: str | None = Field(default=None, max_length=20)
    pages: str | None = Field(default=None, max_length=20)
    doi: str | None = Field(default=None, max_length=210)
    url: str | None = Field(default=None, max_length=500)
    accessed_on: date | None = None

    @field_validator("container_title", "publisher", "volume", "issue", "pages", "doi", "url", mode="before")
    @classmethod
    def _blank_none(cls, v: Any) -> Any:
        return v.strip() or None if isinstance(v, str) else v

    def model_dump(self, **kw: Any) -> dict[str, Any]:  # type: ignore[override]
        d = super().model_dump(**kw)
        d["authors"] = [{k: v for k, v in a.items() if v} for a in d["authors"]]
        if d.get("doi"):
            d["doi"] = d["doi"].removeprefix("https://doi.org/").removeprefix("doi:")
        return d


class ReferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    type: str
    title: str
    authors: list[dict[str, str]]
    year: int
    container_title: str | None
    publisher: str | None
    volume: str | None
    issue: str | None
    pages: str | None
    doi: str | None
    url: str | None
    accessed_on: date | None
    created_at: datetime
    updated_at: datetime


class UsageOut(BaseModel):
    document_id: uuid.UUID
    title: str
    citations: int


class BibtexImportIn(BaseModel):
    bibtex: str = Field(min_length=1, max_length=2_000_000)


class ImportItemOut(BaseModel):
    key: str
    line: int
    bibtex_type: str
    status: Literal["ok", "duplicate", "invalid"]
    reference: dict[str, Any] | None
    errors: list[str]
    warnings: list[str]
    duplicate_of: uuid.UUID | None = None


class ImportPreviewOut(BaseModel):
    items: list[ImportItemOut]
    ok: int
    duplicates: int
    invalid: int


class ImportIn(BaseModel):
    references: list[ReferenceIn] = Field(min_length=1, max_length=1000)


class ImportResultOut(BaseModel):
    created: list[ReferenceOut]
    skipped: list[str]
