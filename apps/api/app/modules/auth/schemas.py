import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.enums import AppRole, ScopeType, UserStatus


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)
    display_name: str = Field(min_length=1, max_length=200)
    student_id: str | None = Field(default=None, max_length=50)
    study_program_id: uuid.UUID | None = None   # opsional; dapat dipilih nanti di profil


class ProfileIn(BaseModel):
    display_name: str = Field(min_length=1, max_length=200)
    student_id: str | None = Field(default=None, max_length=50)
    study_program_id: uuid.UUID | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class PasswordResetRequestIn(BaseModel):
    email: EmailStr


class PasswordResetConfirmIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    new_password: str = Field(min_length=1, max_length=256)


class AuthOptionsOut(BaseModel):
    google_login: bool = False
    password_reset_email: bool
    password_min_length: int


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=1, max_length=256)


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    role: AppRole
    scope_type: ScopeType
    scope_id: uuid.UUID | None
    granted_at: datetime


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: str
    display_name: str
    student_id: str | None
    study_program_id: uuid.UUID | None
    status: UserStatus
    created_at: datetime
    last_login_at: datetime | None
    must_change_password: bool = False
    google_linked: bool = False
    has_password: bool = True


class MeOut(BaseModel):
    user: UserOut
    roles: list[RoleOut]
