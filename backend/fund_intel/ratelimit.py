"""Per-process rate limiter.

Uses slowapi's in-memory backend — fine for a single FastAPI worker. For
multi-worker / horizontally-scaled deployments, swap to the Redis backend
by passing ``storage_uri="redis://..."`` to ``Limiter``.

Trusts ``X-Forwarded-For`` since Caddy (or any reverse proxy) sits in front
in production; in dev the request comes straight from the browser.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address


def _client_ip(request) -> str:
    """Use X-Forwarded-For's left-most entry when present, else the direct peer."""
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return get_remote_address(request)


limiter = Limiter(key_func=_client_ip)
