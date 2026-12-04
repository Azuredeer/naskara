import uuid

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import Principal, client_ip, require_role
from app.core.enums import AppRole
from app.core.errors import AppError, NotFound
from app.modules.access import service
from app.modules.access.models import RoleAssignment
from app.modules.access.schemas import AdminUserOut, AuditLogOut, GrantRoleIn
from app.modules.audit.models import AuditLog
from app.modules.audit.service import record
from app.modules.auth.models import User
from app.modules.auth.schemas import RoleOut, UserOut

router = APIRouter(prefix="/admin", tags=["admin"])
admin = require_role(AppRole.super_admin)


@router.get("/users", response_model=list[AdminUserOut])
def list_users(q: str | None = Query(default=None, max_length=100), limit: int = Query(default=50, le=200),
               offset: int = Query(default=0, ge=0), _: Principal = Depends(admin),
               db: Session = Depends(get_db)) -> list[AdminUserOut]:
    stmt = select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(func.lower(User.email).like(like) | func.lower(User.display_name).like(like))
    return [AdminUserOut(user=UserOut.model_validate(u),
                         roles=[RoleOut.model_validate(r) for r in service.active_roles(db, u.id)])
            for u in db.scalars(stmt)]


@router.post("/users/{user_id}/roles", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
def grant_role(user_id: uuid.UUID, body: GrantRoleIn, request: Request, p: Principal = Depends(admin),
               db: Session = Depends(get_db)) -> RoleOut:
    if db.get(User, user_id) is None:
        raise NotFound("Pengguna tidak ditemukan.")
    ra = service.grant(db, user_id=user_id, role=body.role,
                       scope=service.Scope(body.scope_type, body.scope_id), granted_by=p.user.id)
    record(db, action="role.granted", entity_type="role_assignment", entity_id=ra.id, actor_id=p.user.id,
           ip=client_ip(request), user_id=str(user_id), role=body.role.value,
           scope_type=body.scope_type.value, scope_id=str(body.scope_id) if body.scope_id else None)
    return RoleOut.model_validate(ra)


@router.delete("/role-assignments/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_role(assignment_id: uuid.UUID, request: Request, p: Principal = Depends(admin),
                db: Session = Depends(get_db)) -> Response:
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
               db: Session = Depends(get_db)) -> list[AuditLog]:
    stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)
    if entity_id:
        stmt = stmt.where(AuditLog.entity_id == entity_id)
    return list(db.scalars(stmt))
