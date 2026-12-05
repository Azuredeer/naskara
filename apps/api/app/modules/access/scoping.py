"""Cakupan data untuk admin berscope (multi-kampus).

Admin dengan peran berscope (mis. template_admin di Fakultas X) melihat data pengguna yang prodinya berada di
bawah scope tersebut: universitas ⊃ fakultas ⊃ prodi. super_admin global melihat semuanya, termasuk pengguna yang
belum memilih prodi.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import AppRole, ScopeType
from app.core.errors import AppError, Forbidden
from app.modules.access.service import GLOBAL, Scope, active_roles, has_role, scope_names, validate_scope
from app.modules.org.models import Faculty, StudyProgram

# Peran yang boleh melihat dasbor pilot & umpan balik di scope-nya.
INSIGHT_ROLES = {AppRole.template_admin, AppRole.template_approver}


@dataclass(frozen=True)
class ScopeView:
    scope: Scope
    label: str
    program_ids: frozenset[uuid.UUID] | None  # None = tanpa filter (global)


def program_ids(db: Session, scope: Scope) -> frozenset[uuid.UUID] | None:
    if scope.type == ScopeType.global_:
        return None
    if scope.type == ScopeType.study_program:
        return frozenset({scope.id}) if scope.id else frozenset()
    if scope.type == ScopeType.faculty:
        q = select(StudyProgram.id).where(StudyProgram.faculty_id == scope.id)
    else:
        q = select(StudyProgram.id).join(Faculty, Faculty.id == StudyProgram.faculty_id).where(
            Faculty.university_id == scope.id)
    return frozenset(db.scalars(q))


def label(db: Session, scope: Scope) -> str:
    if scope.type == ScopeType.global_:
        return "Semua kampus"
    n = scope_names(db, scope)
    parts = [n["university"], n["faculty"], n["study_program"]]
    return " · ".join(p for p in parts if p) or scope.type.value


def viewable_scopes(db: Session, user_id: uuid.UUID, roles: set[AppRole] = INSIGHT_ROLES) -> list[Scope]:
    held = active_roles(db, user_id)
    if any(r.role == AppRole.super_admin and r.scope_type == ScopeType.global_ for r in held):
        return [GLOBAL]
    seen: list[Scope] = []
    for r in held:
        s = Scope(r.scope_type, r.scope_id)
        if r.role in roles and s not in seen:
            seen.append(s)
    return seen


def resolve(db: Session, user_id: uuid.UUID, scope_type: ScopeType | None, scope_id: uuid.UUID | None,
            roles: set[AppRole] = INSIGHT_ROLES) -> ScopeView:
    """Scope yang diminta (harus diizinkan), atau scope pertama milik pengguna bila tidak diminta."""
    if scope_type is None:
        allowed = viewable_scopes(db, user_id, roles)
        if not allowed:
            raise Forbidden("Anda tidak memiliki akses ke data ini.")
        scope = allowed[0]
    else:
        scope = Scope(scope_type, scope_id if scope_type != ScopeType.global_ else None)
        try:
            validate_scope(db, scope)
        except AppError as e:
            raise Forbidden("Anda tidak memiliki akses ke scope ini.") from e
        if not has_role(db, user_id, roles, scope):
            raise Forbidden("Anda tidak memiliki akses ke scope ini.")
    return ScopeView(scope, label(db, scope), program_ids(db, scope))


def can_see_program(db: Session, user_id: uuid.UUID, program_id: uuid.UUID | None,
                    roles: set[AppRole] = INSIGHT_ROLES) -> bool:
    """Apakah pengguna boleh melihat data milik orang di prodi ini (None = belum memilih prodi)."""
    if program_id is None:
        return viewable_scopes(db, user_id, roles) == [GLOBAL]
    return has_role(db, user_id, roles, Scope(ScopeType.study_program, program_id))
