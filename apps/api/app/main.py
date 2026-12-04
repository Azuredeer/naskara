from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import check_origin
from app.core.errors import install_error_handlers
from app.modules.access.router import router as admin_router
from app.modules.auth.router import router as auth_router
from app.modules.org.router import router as org_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="USK Academic Writer API",
        version="0.1.0",
        docs_url="/api/docs" if settings.environment != "production" else None,
        openapi_url="/api/openapi.json" if settings.environment != "production" else None,
    )
    install_error_handlers(app)

    v1 = APIRouter(prefix="/api/v1", dependencies=[Depends(check_origin)])
    v1.include_router(auth_router)
    v1.include_router(org_router)
    v1.include_router(admin_router)
    app.include_router(v1)

    @app.get("/api/health", tags=["ops"])
    def health(db: Session = Depends(get_db)) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app


app = create_app()
