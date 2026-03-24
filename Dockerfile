FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir ".[dev]"

COPY alembic.ini .
COPY alembic/ alembic/
COPY app/ app/
COPY tests/ tests/

# Overridden in docker-compose for consumer service
CMD ["uvicorn", "app.api.app:create_app", "--host", "0.0.0.0", "--port", "8000", "--factory"]
