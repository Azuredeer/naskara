FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY pyproject.toml alembic.ini ./
COPY app ./app
COPY alembic ./alembic
COPY seed ./seed
COPY tests ./tests
RUN pip install --upgrade pip && pip install -e ".[dev]"

RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8000
# Migrasi dijalankan eksplisit (docker compose run --rm api alembic upgrade head), bukan otomatis saat start.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
