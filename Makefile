.DEFAULT_GOAL := help
SHELL := /bin/bash

PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

.PHONY: venv
venv: ## Create the virtual environment
	$(PYTHON) -m venv $(VENV)

.PHONY: install
install: ## Install the project with dev dependencies
	$(BIN)/pip install --upgrade pip
	$(BIN)/pip install -e ".[dev]"

.PHONY: hooks
hooks: ## Install pre-commit hooks
	$(BIN)/pre-commit install

.PHONY: lint
lint: ## Run ruff lint checks
	$(BIN)/ruff check src tests

.PHONY: format
format: ## Auto-format the codebase
	$(BIN)/ruff format src tests
	$(BIN)/ruff check --fix src tests

.PHONY: typecheck
typecheck: ## Run mypy static type checks
	$(BIN)/mypy

.PHONY: test
test: ## Run the test suite with coverage
	$(BIN)/pytest

.PHONY: check
check: lint typecheck test ## Run all quality gates

.PHONY: run
run: ## Run the API locally with autoreload
	$(BIN)/uvicorn eka.main:app --reload --host 0.0.0.0 --port 8000

.PHONY: migrate
migrate: ## Apply database migrations to the latest revision
	$(BIN)/alembic upgrade head

.PHONY: migration
migration: ## Autogenerate a new migration (usage: make migration m="message")
	$(BIN)/alembic revision --autogenerate -m "$(m)"

.PHONY: up
up: ## Start the infrastructure (Postgres, Redis, Qdrant)
	docker compose up -d

.PHONY: down
down: ## Stop the infrastructure
	docker compose down

.PHONY: reset
reset: ## DANGER: wipe all data (Postgres/Qdrant/Redis) and recreate a clean schema
	docker compose down -v
	docker compose up -d --wait
	$(BIN)/alembic upgrade head

.PHONY: stack
stack: ## Start the full stack (infra + API + frontend + monitoring)
	docker compose --profile app --profile monitoring up -d --build

.PHONY: stack-down
stack-down: ## Stop the full stack
	docker compose --profile app --profile monitoring down

.PHONY: docker-build
docker-build: ## Build the API and frontend images
	docker build -t eka-api:local .
	docker build -t eka-frontend:local ./frontend

.PHONY: monitoring
monitoring: ## Start Prometheus (:9090) + Grafana (:3001), scraping the host backend
	docker compose --profile monitoring up -d

.PHONY: monitoring-down
monitoring-down: ## Stop Prometheus + Grafana
	docker compose --profile monitoring down

.PHONY: clean
clean: ## Remove caches and build artefacts
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage build dist
	find . -type d -name __pycache__ -exec rm -rf {} +
