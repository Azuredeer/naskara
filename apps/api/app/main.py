import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import DbSession
from app.core.deps import check_origin
from app.core.errors import install_error_handlers
from app.modules.access.router import people_router
from app.modules.access.router import router as admin_router
from app.modules.auth.router import router as auth_router
from app.modules.documents.router import router as documents_router
from app.modules.feedback.router import router as feedback_router
from app.modules.guidelines.files import router as institution_files_router
from app.modules.guidelines.router import router as guidelines_router
from app.modules.guidelines.source_router import router as guideline_sources_router
from app.modules.ledger import anchoring
from app.modules.ledger.router import router as ledger_router
from app.modules.org.router import router as org_router
from app.modules.references.router import router as academic_router
from app.modules.rendering.router import router as rendering_router
from app.modules.stats.router import router as stats_router
from app.modules.settings.router import router as settings_router
from app.modules.templates.router import admin as templates_admin_router
from app.modules.templates.router import catalog_router
from app.modules.templates.router import public as templates_router


def create_app(*, background_tasks: bool = True) -> FastAPI:
    settings = get_settings()
    if settings.environment == "production" and (problems := settings.production_problems()):
        raise RuntimeError("Konfigurasi produksi tidak aman/tidak lengkap:\n- " + "\n- ".join(problems))
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        stop = threading.Event()
        if background_tasks:
            anchoring.start(stop)  # cap waktu buku besar ke Bitcoin secara berkala (OpenTimestamps)
        yield
        stop.set()

    app = FastAPI(
        lifespan=lifespan,
        title="Naskara API",
        version="0.1.0",
        docs_url="/api/docs" if settings.environment != "production" else None,
        openapi_url="/api/openapi.json" if settings.environment != "production" else None,
    )
    install_error_handlers(app)

    @app.middleware("http")
    async def no_store_json(request, call_next):  # type: ignore[no-untyped-def]
        # Respons JSON API berisi data pribadi/terkini: jangan disimpan cache browser/proxy.
        response = await call_next(request)
        if response.headers.get("content-type", "").startswith("application/json"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    v1 = APIRouter(prefix="/api/v1", dependencies=[Depends(check_origin)])
    v1.include_router(auth_router)
    v1.include_router(org_router)
    v1.include_router(admin_router)
    v1.include_router(people_router)
    v1.include_router(guidelines_router)
    v1.include_router(institution_files_router)
    v1.include_router(guideline_sources_router)
    v1.include_router(templates_admin_router)
    v1.include_router(templates_router)
    v1.include_router(catalog_router)
    v1.include_router(documents_router)
    v1.include_router(rendering_router)
    v1.include_router(academic_router)
    v1.include_router(feedback_router)
    v1.include_router(stats_router)
    v1.include_router(ledger_router)
    v1.include_router(settings_router)
    app.include_router(v1)

    @app.get("/api/health", tags=["ops"])
    def health(db: Session = DbSession) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app


app = create_app()
