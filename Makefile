PYTHON ?= python3.12
COMPOSE ?= docker compose

.PHONY: up down migrate seed-demo test lint format load-test

up:
	$(COMPOSE) up -d
	$(COMPOSE) logs -f backend

down:
	$(COMPOSE) down -v

migrate:
	cd backend && alembic upgrade head

seed-demo:
	cd backend && $(PYTHON) -m scripts.seed_demo

test:
	cd backend && pytest -m "not e2e"

test-unit:
	cd backend && pytest tests/unit

test-integration:
	cd backend && pytest tests/integration

test-contract:
	cd backend && pytest tests/contract

lint:
	cd backend && ruff check src tests
	cd backend && mypy src

format:
	cd backend && ruff format src tests
	cd backend && ruff check --fix src tests

load-test:
	cd backend && locust -f tests/load/locustfile.py --host http://localhost:8000
