"""Liveness and readiness endpoints.

Mounted outside `/api` — orchestrators (Docker healthcheck, Kubernetes probes)
expect these at the root. They are deliberately lightweight and unauthenticated.
"""

import logging
from pathlib import Path

from fastapi import APIRouter, Response
from sqlalchemy import text

from .config import settings
from .db import async_engine

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health", include_in_schema=False)
async def health() -> dict:
    """Liveness: 200 if the process is alive and the event loop responds."""
    return {"status": "ok"}


@router.get("/ready", include_in_schema=False)
async def ready(response: Response) -> dict:
    """Readiness: checks DB reachability, upload dir, and Anthropic key presence."""
    checks: dict[str, str] = {}
    failures: list[str] = []

    # DB
    try:
        async with async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:  # noqa: BLE001 — readiness must never raise
        checks["database"] = f"error: {exc}"
        failures.append("database")

    # Upload directory writable
    try:
        upload_dir = Path(settings.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        probe = upload_dir / ".ready_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        checks["upload_dir"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["upload_dir"] = f"error: {exc}"
        failures.append("upload_dir")

    # Anthropic key (required for NL query; warn-only)
    checks["anthropic_key"] = "ok" if settings.anthropic_api_key else "missing"

    if failures:
        response.status_code = 503
        logger.warning("readiness failed: %s", ",".join(failures))
    return {"status": "ok" if not failures else "degraded", "checks": checks}
