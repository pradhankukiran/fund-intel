"""Per-process / shared rate limiter.

Storage backend:
  * ``FUND_INTEL_REDIS_URL`` set   → slowapi uses Redis (shared across replicas).
  * unset                         → slowapi uses in-memory (single-process only).

Trusts ``X-Forwarded-For`` since Caddy (or any reverse proxy) sits in front
in production; in dev the request comes straight from the browser.
"""

from __future__ import annotations

import logging

from slowapi import Limiter
from slowapi.util import get_remote_address

from .config import settings

logger = logging.getLogger(__name__)


def _client_ip(request) -> str:
    """Use X-Forwarded-For's left-most entry when present, else the direct peer."""
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return get_remote_address(request)


_storage_uri = settings.redis_url or "memory://"
if settings.redis_url:
    logger.info("rate limiter using Redis storage")
else:
    logger.info("rate limiter using in-memory storage (single-process)")

limiter = Limiter(key_func=_client_ip, storage_uri=_storage_uri)
