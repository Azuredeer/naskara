import uuid

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.deps import Principal, client_ip, current_principal, require_role
from app.core.enums import AppRole, FeedbackStatus
from app.modules.feedback import schemas, service

router = APIRouter(tags=["feedback"])
admin_only = require_role(AppRole.super_admin)


@router.post("/feedback", response_model=schemas.FeedbackCreated, status_code=status.HTTP_201_CREATED)
def send_feedback(body: schemas.FeedbackIn, request: Request, p: Principal = Depends(current_principal),
                  db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    return service.create(db, settings, p.user, body, user_agent=request.headers.get("user-agent"),
                          ip=client_ip(request))


@router.get("/admin/feedback", response_model=list[schemas.FeedbackOut])
def list_feedback(status_: FeedbackStatus | None = Query(default=None, alias="status"),
                  limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0),
                  _: Principal = Depends(admin_only), db: Session = Depends(get_db)):
    return service.list_feedback(db, status=status_, limit=limit, offset=offset)


@router.patch("/admin/feedback/{feedback_id}", response_model=schemas.FeedbackOut)
def update_feedback(feedback_id: uuid.UUID, body: schemas.FeedbackUpdate, request: Request,
                    p: Principal = Depends(admin_only), db: Session = Depends(get_db)):
    return service.update(db, feedback_id, body, p.user, client_ip(request))
