"""Pytest fixtures.

Each test run creates/drops a temp `fund_intel_test_{pid}` database on the same
Postgres instance used for dev. Per-test rollback is provided via a nested
transaction on an outer savepoint.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

# Override settings BEFORE the app is imported.
_TEST_DB_NAME = f"fund_intel_test_{uuid.uuid4().hex[:8]}"
_DEV_URL_ASYNC = "postgresql+asyncpg://fund_intel:postgres@localhost:5432"
_DEV_URL_SYNC = "postgresql+psycopg://fund_intel:postgres@localhost:5432"

os.environ["FUND_INTEL_DATABASE_URL"] = f"{_DEV_URL_ASYNC}/{_TEST_DB_NAME}"
os.environ["FUND_INTEL_SYNC_DATABASE_URL"] = f"{_DEV_URL_SYNC}/{_TEST_DB_NAME}"
os.environ["FUND_INTEL_ENVIRONMENT"] = "dev"
# Sanity: make sure .env from dev doesn't leak an Anthropic key into tests.
os.environ.pop("FUND_INTEL_ANTHROPIC_API_KEY", None)
os.environ["FUND_INTEL_ANTHROPIC_API_KEY"] = ""


def _patch_engine_to_nullpool() -> None:
    """Swap the async engine to NullPool to avoid cross-loop pool leakage in tests."""
    import fund_intel.db as db_module

    db_module.async_engine = create_async_engine(
        os.environ["FUND_INTEL_DATABASE_URL"],
        poolclass=NullPool,
        echo=False,
    )
    db_module.AsyncSessionLocal = async_sessionmaker(
        db_module.async_engine, class_=AsyncSession, expire_on_commit=False
    )


_patch_engine_to_nullpool()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def _create_test_db() -> AsyncIterator[None]:
    """Create the per-session test database (with all tables) and drop it at teardown."""
    admin = create_async_engine(f"{_DEV_URL_ASYNC}/postgres", isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        await conn.execute(text(f'DROP DATABASE IF EXISTS "{_TEST_DB_NAME}"'))
        await conn.execute(text(f'CREATE DATABASE "{_TEST_DB_NAME}"'))
    await admin.dispose()

    # Build schema from SQLAlchemy models — avoids alembic's own asyncio.run nesting.
    from fund_intel.db import async_engine
    from fund_intel.models import Base

    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    await async_engine.dispose()
    admin = create_async_engine(f"{_DEV_URL_ASYNC}/postgres", isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        await conn.execute(
            text(
                f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                f"WHERE datname = '{_TEST_DB_NAME}' AND pid <> pg_backend_pid()"
            )
        )
        await conn.execute(text(f'DROP DATABASE IF EXISTS "{_TEST_DB_NAME}"'))
    await admin.dispose()


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Session with automatic rollback at test teardown."""
    from fund_intel.db import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """ASGI test client for API-level tests."""
    from fund_intel.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture(autouse=True)
async def _truncate_between_tests() -> AsyncIterator[None]:
    """Wipe data between tests (cheaper than rollback-in-savepoint given our setup)."""
    yield
    from fund_intel.db import async_engine

    async with async_engine.begin() as conn:
        await _truncate_all(conn)


async def _truncate_all(conn: AsyncConnection) -> None:
    await conn.execute(
        text(
            "TRUNCATE TABLE trades, positions, daily_snapshots, "
            "computed_metrics, strategy_tags, data_sources RESTART IDENTITY CASCADE"
        )
    )
