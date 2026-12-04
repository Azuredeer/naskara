"""RBAC berscope (desain teknis §8). Peran berscope lebih tinggi mencakup scope di bawahnya:
global ⊃ universitas ⊃ fakultas ⊃ prodi. super_admin global mencakup semua peran."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import AppRole, ScopeType
from app.core.errors import Conflict, NotFound
from app.modules.access.models import RoleAssignment
from app.modules.org.models import Faculty, StudyProgram, University


@dataclass(frozen=True)
class Scope:
    type: ScopeType
    id: uuid.UUID | None = None

    @classmethod
    def global_(cls) -> "Scope":
        return cls(ScopeType.global_)


GLOBAL = Scope.global_()

_SCOPE_MODEL = {ScopeType.university: University, ScopeType.faculty: Faculty,
                ScopeType.study_program: StudyProgram}


def active_roles(db: Session, user_id: uuid.UUID) -> list[RoleAssignment]:
    return list(db.scalars(select(RoleAssignment).where(
        RoleAssignment.user_id == user_id, RoleAssignment.revoked_at.is_(None)
    ).order_by(RoleAssignment.granted_at)))


def _ancestors(db: Session, scope: Scope) -> set[Scope]:
    """Scope itu sendiri beserta semua scope di atasnya."""
    chain = {scope, GLOBAL}
    if scope.type == ScopeType.study_program:
        sp = db.get(StudyProgram, scope.id)
        if sp:
            scope = Scope(ScopeType.faculty, sp.faculty_id)
            chain.add(scope)
    if scope.type == ScopeType.faculty:
        fac = db.get(Faculty, scope.id)
        if fac:
            chain.add(Scope(ScopeType.university, fac.university_id))
    return chain


def has_role(db: Session, user_id: uuid.UUID, roles: set[AppRole], scope: Scope = GLOBAL) -> bool:
    held = active_roles(db, user_id)
    if any(r.role == AppRole.super_admin and r.scope_type == ScopeType.global_ for r in held):
        return True
    allowed = _ancestors(db, scope)
    return any(r.role in roles and Scope(r.scope_type, r.scope_id) in allowed for r in held)


def validate_scope(db: Session, scope: Scope) -> None:
    if scope.type == ScopeType.global_:
        if scope.id is not None:
            raise Conflict("Scope global tidak boleh memiliki scope_id.", code="invalid_scope")
        return
    if scope.id is None or db.get(_SCOPE_MODEL[scope.type], scope.id) is None:
        raise NotFound(f"Scope {scope.type.value} tidak ditemukan.", code="scope_not_found")


def grant(db: Session, *, user_id: uuid.UUID, role: AppRole, scope: Scope,
          granted_by: uuid.UUID | None) -> RoleAssignment:
    validate_scope(db, scope)
    existing = db.scalar(select(RoleAssignment).where(
        RoleAssignment.user_id == user_id, RoleAssignment.role == role,
        RoleAssignment.scope_type == scope.type,
        RoleAssignment.scope_id.is_(None) if scope.id is None else RoleAssignment.scope_id == scope.id,
        RoleAssignment.revoked_at.is_(None)))
    if existing:
        raise Conflict("Peran ini sudah aktif untuk pengguna tersebut.", code="role_already_granted")
    ra = RoleAssignment(user_id=user_id, role=role, scope_type=scope.type, scope_id=scope.id,
                        granted_by=granted_by)
    db.add(ra)
    db.flush()
    return ra


def revoke(db: Session, assignment: RoleAssignment) -> None:
    if assignment.revoked_at is not None:
        raise Conflict("Peran ini sudah dicabut.", code="role_already_revoked")
    assignment.revoked_at = datetime.now(UTC)
