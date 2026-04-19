# Convenience wrappers. All commands assume dev Postgres is running
# (`docker compose up -d db` from repo root).

.PHONY: help test fmt lint check migrate seed clean

help:
	@echo "Targets:"
	@echo "  test      run backend tests"
	@echo "  fmt       format backend code (ruff)"
	@echo "  lint      lint backend code (ruff check)"
	@echo "  check     lint + test"
	@echo "  migrate   apply alembic migrations to dev DB"
	@echo "  seed      generate synthetic statement + ingest via API"
	@echo "  clean     remove __pycache__ and .pytest_cache"

test:
	cd backend && uv run pytest -v

fmt:
	cd backend && uv run ruff format .

lint:
	cd backend && uv run ruff check .

check: lint test

migrate:
	cd backend && uv run alembic upgrade head

seed:
	uv run python --directory backend ../scripts/seed.py || \
	cd backend && uv run python ../scripts/seed.py

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type d -name .pytest_cache -prune -exec rm -rf {} +
	find . -type d -name .ruff_cache -prune -exec rm -rf {} +
