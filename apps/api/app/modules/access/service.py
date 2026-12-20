"""RBAC berscope (desain teknis §8). Peran berscope lebih tinggi mencakup scope di bawahnya:
global ⊃ universitas ⊃ fakultas ⊃ prodi. super_admin global mencakup semua peran."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.core.enums import AppRole, ScopeType
from app.core.errors import Conflict, Forbidden, NotFound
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


_ROLES_KEY = "access.active_roles"


def active_roles(db: Session, user_id: uuid.UUID) -> list[RoleAssignment]:
    """Peran aktif pengguna. Di-cache per transaksi: halaman daftar memeriksa peran untuk setiap baris (pedoman,
    template), yang sebelumnya berarti satu query per baris. Cache dibuang saat peran diubah dan saat transaksi
    selesai (commit/rollback), jadi request berikutnya selalu membaca data terbaru."""
    cache: dict[uuid.UUID, list[RoleAssignment]] = db.info.setdefault(_ROLES_KEY, {})
    if user_id not in cache:
        cache[user_id] = list(db.scalars(select(RoleAssignment).where(
            RoleAssignment.user_id == user_id, RoleAssignment.revoked_at.is_(None)
        ).order_by(RoleAssignment.granted_at)))
    return list(cache[user_id])


def _forget_roles(db: Session) -> None:
    db.info.pop(_ROLES_KEY, None)


@event.listens_for(Session, "after_commit")
@event.listens_for(Session, "after_soft_rollback")
def _clear_roles_cache(session: Session, *_: object) -> None:
    _forget_roles(session)


def ancestors(db: Session, scope: Scope) -> set[Scope]:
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
    allowed = ancestors(db, scope)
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
    _forget_roles(db)
    return ra


def revoke(db: Session, assignment: RoleAssignment) -> None:
    if assignment.revoked_at is not None:
        raise Conflict("Peran ini sudah dicabut.", code="role_already_revoked")
    assignment.revoked_at = datetime.now(UTC)
    _forget_roles(db)


def require_scope_role(db: Session, user_id: uuid.UUID, roles: set[AppRole], scope: Scope,
                       action: str = "tindakan ini") -> None:
    if not has_role(db, user_id, roles, scope):
        raise Forbidden(f"Anda tidak memiliki peran {'/'.join(sorted(r.value for r in roles))} "
                        f"di scope ini untuk {action}.")


def scope_names(db: Session, scope: Scope) -> dict[str, str | None]:
    """Nama universitas/fakultas/prodi untuk scope (dipakai snapshot template)."""
    out: dict[str, str | None] = {"university": None, "faculty": None, "study_program": None}
    fac_id = uni_id = None
    if scope.type == ScopeType.study_program:
        sp = db.get(StudyProgram, scope.id)
        out["study_program"], fac_id = (sp.name, sp.faculty_id) if sp else (None, None)
    elif scope.type == ScopeType.faculty:
        fac_id = scope.id
    elif scope.type == ScopeType.university:
        uni_id = scope.id
    if fac_id:
        fac = db.get(Faculty, fac_id)
        if fac:
            out["faculty"], uni_id = fac.name, fac.university_id
    if uni_id:
        uni = db.get(University, uni_id)
        out["university"] = uni.name if uni else None
    return out
