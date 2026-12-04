"""Worker Celery untuk render (ADR-008). Dijalankan di container renderer (Linux + TeX Live):

    celery -A app.worker worker --loglevel=info --concurrency=2

Status job disimpan di PostgreSQL (render_jobs), bukan hanya di broker.
"""

import uuid

from celery import Celery
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registrasi model)
from app.core.config import get_settings
from app.core.db import get_engine
from app.core.storage import get_storage

settings = get_settings()
celery_app = Celery("usk", broker=settings.redis_url)
celery_app.conf.update(
    task_acks_late=True,  # job tidak hilang bila worker mati di tengah render
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    task_time_limit=settings.render_total_timeout_s + 60,
    broker_connection_retry_on_startup=True,
)


@celery_app.task(name="render_document", autoretry_for=(ConnectionError, OSError), retry_backoff=True, max_retries=3)
def render_document(job_id: str) -> str:
    from app.modules.rendering.service import run_render

    with Session(get_engine()) as db, db.begin():
        job = run_render(db, uuid.UUID(job_id), get_storage(), settings)
        return job.status.value
