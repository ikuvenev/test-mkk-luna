.PHONY: up down build migrate logs logs-api logs-consumer test lint format restart ps

up:
	docker compose up --build -d

down:
	docker compose down

build:
	docker compose build

migrate:
	docker compose exec api alembic upgrade head

logs:
	docker compose logs -f

logs-api:
	docker compose logs -f api

logs-consumer:
	docker compose logs -f consumer

test:
	docker compose exec api pytest -v

lint:
	ruff check app/ tests/
	ruff format --check app/ tests/

format:
	ruff check --fix app/ tests/
	ruff format app/ tests/

restart:
	docker compose restart api consumer

ps:
	docker compose ps
