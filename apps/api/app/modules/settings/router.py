from datetime import datetime

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import DbSession
from app.core.deps import Principal, client_ip, current_principal
from app.core.enums import AppRole
from app.core.errors import Forbidden
from app.modules.access import service as access
from app.modules.settings import service

router = APIRouter(prefix="/admin/settings", tags=["admin"])


class GoogleSettingsOut(BaseModel):
    enabled: bool
    source: str | None  # "admin" (diisi di aplikasi) | "server" (variabel lingkungan) | None
    client_id: str | None
    secret_hint: str | None
    redirect_uri: str
    javascript_origin: str
    updated_at: datetime | None


class GoogleSettingsIn(BaseModel):
    client_id: str = Field(min_length=20, max_length=200)
    client_secret: str | None = Field(default=None, max_length=200)  # kosong = pakai secret yang tersimpan


def _require_super_admin(db: Session, p: Principal) -> None:
    if not access.has_role(db, p.user.id, {AppRole.super_admin}):
        raise Forbidden("Hanya super admin yang dapat mengubah pengaturan sistem.")


@router.get("/google", response_model=GoogleSettingsOut)
def get_google(p: Principal = Depends(current_principal), db: Session = DbSession,
               settings: Settings = Depends(get_settings)) -> GoogleSettingsOut:
    _require_super_admin(db, p)
    return GoogleSettingsOut(**service.google_status(db, settings))


@router.put("/google", response_model=GoogleSettingsOut)
def put_google(body: GoogleSettingsIn, request: Request, p: Principal = Depends(current_principal),
               db: Session = DbSession, settings: Settings = Depends(get_settings)) -> GoogleSettingsOut:
    _require_super_admin(db, p)
    service.set_google(db, p.user.id, body.client_id, body.client_secret, ip=client_ip(request))
    return GoogleSettingsOut(**service.google_status(db, settings))


@router.delete("/google", status_code=status.HTTP_204_NO_CONTENT)
def delete_google(request: Request, p: Principal = Depends(current_principal), db: Session = DbSession) -> Response:
    _require_super_admin(db, p)
    service.clear_google(db, p.user.id, ip=client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
