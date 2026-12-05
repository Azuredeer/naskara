import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.deps import Principal, client_ip, current_principal
from app.core.enums import FeedbackStatus, ScopeType
from app.core.errors import Forbidden
from app.modules.access import scoping
from app.modules.feedback import schemas, service

router = APIRouter(tags=["feedback"])


@router.post("/feedback", response_model=schemas.FeedbackCreated, status_code=status.HTTP_201_CREATED)
def send_feedback(body: schemas.FeedbackIn, request: Request, p: Principal = Depends(current_principal),
                  db: Session = DbSession, settings: Settings = Depends(get_settings)):
    return service.create(db, settings, p.user, body, user_agent=request.headers.get("user-agent"),
                          ip=client_ip(request))


@router.get("/admin/feedback", response_model=list[schemas.FeedbackOut])
def list_feedback(status_: FeedbackStatus | None = Query(default=None, alias="status"),
                  limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0),
                  scope_type: ScopeType | None = None, scope_id: uuid.UUID | None = None,
                  p: Principal = Depends(current_principal), db: Session = DbSession):
    view = scoping.resolve(db, p.user.id, scope_type, scope_id)
    return service.list_feedback(db, status=status_, limit=limit, offset=offset, programs=view.program_ids)


@router.patch("/admin/feedback/{feedback_id}", response_model=schemas.FeedbackOut)
def update_feedback(feedback_id: uuid.UUID, body: schemas.FeedbackUpdate, request: Request,
                    p: Principal = Depends(current_principal), db: Session = DbSession):
    if not scoping.viewable_scopes(db, p.user.id):
        raise Forbidden("Anda tidak memiliki akses ke umpan balik.")
    return service.update(db, feedback_id, body, p.user, client_ip(request))
