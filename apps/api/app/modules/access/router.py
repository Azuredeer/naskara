import uuid

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import DbSession
from app.core.deps import Principal, client_ip, current_principal, require_role
from app.core.enums import AppRole
from app.core.errors import AppError, Forbidden, NotFound
from app.modules.access import service
from app.modules.access.models import RoleAssignment
from app.modules.access.schemas import AdminUserOut, AuditLogOut, GrantRoleIn, PersonOut
from app.modules.audit.models import AuditLog
from app.modules.audit.service import record
from app.modules.auth import service as auth
from app.modules.auth.models import User
from app.modules.auth.schemas import RoleOut, UserOut

router = APIRouter(prefix="/admin", tags=["admin"])
admin = require_role(AppRole.super_admin)


@router.get("/users", response_model=list[AdminUserOut])
def list_users(q: str | None = Query(default=None, max_length=100), limit: int = Query(default=50, le=200),
               offset: int = Query(default=0, ge=0), _: Principal = Depends(admin),
               db: Session = DbSession) -> list[AdminUserOut]:
    stmt = select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(func.lower(User.email).like(like) | func.lower(User.display_name).like(like))
    return [AdminUserOut(user=UserOut.model_validate(u),
                         roles=[RoleOut.model_validate(r) for r in service.active_roles(db, u.id)])
            for u in db.scalars(stmt)]


@router.post("/users/{user_id}/roles", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
def grant_role(user_id: uuid.UUID, body: GrantRoleIn, request: Request, p: Principal = Depends(admin),
               db: Session = DbSession) -> RoleOut:
    if db.get(User, user_id) is None:
        raise NotFound("Pengguna tidak ditemukan.")
    ra = service.grant(db, user_id=user_id, role=body.role,
                       scope=service.Scope(body.scope_type, body.scope_id), granted_by=p.user.id)
    record(db, action="role.granted", entity_type="role_assignment", entity_id=ra.id, actor_id=p.user.id,
           ip=client_ip(request), user_id=str(user_id), role=body.role.value,
           scope_type=body.scope_type.value, scope_id=str(body.scope_id) if body.scope_id else None)
    return RoleOut.model_validate(ra)


@router.post("/users/{user_id}/reset-password")
def reset_user_password(user_id: uuid.UUID, request: Request, p: Principal = Depends(admin),
                        db: Session = DbSession) -> dict[str, str]:
    """Password sementara (ditampilkan sekali ke admin). Semua sesi pengguna dicabut; ia wajib mengganti
    password saat login berikutnya."""
    user = db.get(User, user_id)
    if user is None:
        raise NotFound("Pengguna tidak ditemukan.")
    return {"temporary_password": auth.admin_reset_password(db, p.user, user, ip=client_ip(request))}


@router.delete("/role-assignments/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_role(assignment_id: uuid.UUID, request: Request, p: Principal = Depends(admin),
                db: Session = DbSession) -> Response:
    ra = db.get(RoleAssignment, assignment_id)
    if ra is None:
        raise NotFound("Penugasan peran tidak ditemukan.")
    if ra.user_id == p.user.id and ra.role == AppRole.super_admin:
        raise AppError("Tidak dapat mencabut peran super_admin milik sendiri.", code="self_revoke_forbidden",
                       status_code=409)
    service.revoke(db, ra)
    record(db, action="role.revoked", entity_type="role_assignment", entity_id=ra.id, actor_id=p.user.id,
           ip=client_ip(request), user_id=str(ra.user_id), role=ra.role.value)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/audit-logs", response_model=list[AuditLogOut])
def audit_logs(entity_type: str | None = None, entity_id: uuid.UUID | None = None,
               limit: int = Query(default=100, le=500), _: Principal = Depends(admin),
               db: Session = DbSession) -> list[AuditLog]:
    stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)
    if entity_id:
        stmt = stmt.where(AuditLog.entity_id == entity_id)
    return list(db.scalars(stmt))


people_router = APIRouter(prefix="/admin", tags=["admin"])
STAFF_ROLES = {AppRole.template_admin, AppRole.template_approver, AppRole.super_admin}


@people_router.get("/people", response_model=list[PersonOut])
def people(ids: str = Query(max_length=4000), p: Principal = Depends(current_principal),
           db: Session = DbSession) -> list[PersonOut]:
    """Nama pengguna untuk ditampilkan di jejak verifikasi/review (khusus staf template)."""
    if not any(r.role in STAFF_ROLES for r in service.active_roles(db, p.user.id)):
        raise Forbidden("Hanya staf template yang dapat melihat data ini.")
    try:
        wanted = {uuid.UUID(x) for x in ids.split(",") if x.strip()}
    except ValueError as e:
        raise AppError("Parameter ids tidak valid.", code="invalid_ids", status_code=422) from e
    if not wanted:
        return []
    return [PersonOut(id=u.id, display_name=u.display_name, email=u.email)
            for u in db.scalars(select(User).where(User.id.in_(list(wanted)[:200])))]
