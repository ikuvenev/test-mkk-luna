# Payment Processing Service

Async payment processing microservice. FastAPI + PostgreSQL + RabbitMQ.

## Stack

- Python 3.12
- FastAPI + Pydantic v2
- SQLAlchemy 2.0 (async)
- PostgreSQL 16
- RabbitMQ 3.13 (FastStream)
- Alembic
- Docker + docker-compose

## Quick start

```bash
docker compose up --build -d
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- RabbitMQ Management: http://localhost:15672 (guest/guest)

## Configuration

```bash
cp .env.example .env
```

See `.env.example` for all available variables.

## Tests

```bash
make test
```

Requires running Docker containers (tests use the same PostgreSQL instance).

## Makefile

```
make up             — start all services
make down           — stop all services
make logs           — follow all logs
make logs-api       — follow API logs
make logs-consumer  — follow consumer logs
make migrate        — run alembic migrations
make test           — run tests
make lint           — check code style
make restart        — restart api + consumer
```
