from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import Principal, require_role
from app.core.enums import AppRole
from app.modules.stats import service

router = APIRouter(tags=["stats"])


@router.get("/admin/stats")
def pilot_stats(days: int = Query(default=7, ge=1, le=90), _: Principal = Depends(require_role(AppRole.super_admin)),
                db: Session = Depends(get_db)) -> dict[str, Any]:
    return service.pilot_stats(db, days)
