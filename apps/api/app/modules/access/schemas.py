import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import AppRole, ScopeType
from app.modules.auth.schemas import RoleOut, UserOut


class GrantRoleIn(BaseModel):
    role: AppRole
    scope_type: ScopeType = ScopeType.global_
    scope_id: uuid.UUID | None = None


class AdminUserOut(BaseModel):
    user: UserOut
    roles: list[RoleOut]


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: int
    actor_id: uuid.UUID | None
    action: str
    entity_type: str
    entity_id: uuid.UUID | None
    metadata: dict[str, Any] = Field(validation_alias="metadata_")
    created_at: datetime


class PersonOut(BaseModel):
    id: uuid.UUID
    display_name: str
    email: str
