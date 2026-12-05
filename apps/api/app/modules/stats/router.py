import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import DbSession
from app.core.deps import Principal, current_principal
from app.core.enums import ScopeType
from app.modules.access import scoping
from app.modules.stats import service

router = APIRouter(tags=["stats"])


@router.get("/admin/insight-scopes")
def insight_scopes(p: Principal = Depends(current_principal), db: Session = DbSession) -> list[dict[str, Any]]:
    """Cakupan yang boleh dilihat pengguna di Dasbor pilot & Umpan balik (kosong = tidak punya akses)."""
    return [{"scope_type": s.type.value, "scope_id": s.id, "label": scoping.label(db, s)}
            for s in scoping.viewable_scopes(db, p.user.id)]


@router.get("/admin/stats")
def pilot_stats(days: int = Query(default=7, ge=1, le=90), scope_type: ScopeType | None = None,
                scope_id: uuid.UUID | None = None, p: Principal = Depends(current_principal),
                db: Session = DbSession) -> dict[str, Any]:
    view = scoping.resolve(db, p.user.id, scope_type, scope_id)
    stats = service.pilot_stats(db, days, view.program_ids)
    stats["scope"] = {"scope_type": view.scope.type.value, "scope_id": view.scope.id, "label": view.label}
    return stats
