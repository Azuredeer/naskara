import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.core.enums import FeedbackCategory, FeedbackStatus


class FeedbackIn(BaseModel):
    category: FeedbackCategory
    message: str = Field(min_length=1, max_length=4000)
    page_path: str | None = Field(default=None, max_length=500)
    document_id: uuid.UUID | None = None
    render_job_id: uuid.UUID | None = None


class FeedbackCreated(BaseModel):
    id: uuid.UUID
    created_at: datetime


class FeedbackOut(BaseModel):
    id: uuid.UUID
    category: FeedbackCategory
    status: FeedbackStatus
    message: str
    page_path: str | None
    context: dict
    admin_note: str | None
    created_at: datetime
    updated_at: datetime
    user_id: uuid.UUID | None
    user_email: str | None
    user_name: str | None
    user_study_program: str | None = None
    document_id: uuid.UUID | None
    document_title: str | None
    handled_by_name: str | None


class FeedbackUpdate(BaseModel):
    status: FeedbackStatus
    admin_note: str | None = Field(default=None, max_length=2000)
