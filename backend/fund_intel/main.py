import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi import _rate_limit_exceeded_handler

from . import health
from .config import settings
from .ratelimit import limiter
from .routers import audit, metrics, query, tearsheet, upload

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    logger.info("Startup complete. Run `alembic upgrade head` if schema is behind.")
    yield


app = FastAPI(title="Fund-Intel", version="0.1.0", lifespan=lifespan)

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
