# Convenience wrappers. All commands assume dev Postgres is running
# (`docker compose up -d db` from repo root).

.PHONY: help test test-backend test-frontend fmt lint lint-frontend check migrate seed clean

help:
	@echo "Targets:"
	@echo "  test           run backend + frontend tests"
	@echo "  test-backend   run pytest (backend)"
	@echo "  test-frontend  run vitest + tsc (frontend)"
	@echo "  fmt            format backend code (ruff)"
	@echo "  lint           lint backend code (ruff check)"
	@echo "  lint-frontend  lint frontend (eslint)"
	@echo "  check          lint (backend+frontend) + tests"
	@echo "  migrate        apply alembic migrations to dev DB"
	@echo "  seed           generate synthetic statement + ingest via API"
	@echo "  clean          remove __pycache__ and .pytest_cache"

test: test-backend test-frontend

test-backend:
	cd backend && uv run pytest -v

test-frontend:
	cd frontend && npm run typecheck && npm test

fmt:
	cd backend && uv run ruff format .

lint:
	cd backend && uv run ruff check .

lint-frontend:
	cd frontend && npm run lint

check: lint lint-frontend test

migrate:
	cd backend && uv run alembic upgrade head

seed:
	uv run python --directory backend ../scripts/seed.py || \
	cd backend && uv run python ../scripts/seed.py

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type d -name .pytest_cache -prune -exec rm -rf {} +
	find . -type d -name .ruff_cache -prune -exec rm -rf {} +
