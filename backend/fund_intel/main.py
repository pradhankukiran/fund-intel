import logging
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import sentry_sdk
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from . import health
from .config import settings
from .logging_config import configure_logging, request_id_var
from .ratelimit import limiter
from .routers import audit, metrics, query, tearsheet, upload

configure_logging()
logger = logging.getLogger(__name__)

# Sentry: initialized only when SENTRY_DSN is present in the environment.
if os.getenv("SENTRY_DSN"):
    sentry_sdk.init(
        environment=settings.environment,
        traces_sample_rate=0.1,
        profiles_sample_rate=0.0,
    )
    logger.info("Sentry initialized")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    logger.info("Startup complete. Run `alembic upgrade head` if schema is behind.")
    yield


app = FastAPI(title="Fund-Intel", version="0.1.0", lifespan=lifespan)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Bind a per-request ID for structured logs and echo it back to clients."""
    rid = request.headers.get("x-request-id") or uuid.uuid4().hex
    token = request_id_var.set(rid)
    try:
        response = await call_next(request)
        response.headers["x-request-id"] = rid
        return response
    finally:
        request_id_var.reset(token)


# Rate limiter (in-memory; see ratelimit.py for Redis swap notes).
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

# Orchestrator probes at root path (outside /api).
app.include_router(health.router)

app.include_router(upload.router, prefix="/api")
app.include_router(metrics.router, prefix="/api")
app.include_router(query.router, prefix="/api")
app.include_router(tearsheet.router, prefix="/api")
app.include_router(audit.router, prefix="/api")

# Prometheus scrape endpoint — exposed after routers so built-in instrumentation
# sees every request path.
Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)
