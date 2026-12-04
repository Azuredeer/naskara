# Build context = root repo (API memakai packages/core, packages/schemas, layout pack, template-library).
#   docker build -f apps/api/Dockerfile .
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /repo/apps/api

COPY packages/schemas /repo/packages/schemas
COPY packages/core /repo/packages/core
COPY services/renderer /repo/services/renderer
COPY template-library /repo/template-library
COPY fixtures/dummy /repo/fixtures/dummy
COPY apps/api /repo/apps/api
RUN pip install --upgrade pip && pip install -c requirements.lock -e /repo/packages/core -e /repo/services/renderer -e ".[dev]"

RUN useradd --create-home --uid 10001 app && mkdir -p /repo/apps/api/var/storage && chown -R app /repo/apps/api/var
USER app
EXPOSE 8000
# Migrasi dijalankan eksplisit (docker compose run --rm api alembic upgrade head), bukan otomatis saat start.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
