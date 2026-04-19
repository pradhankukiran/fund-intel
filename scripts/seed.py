"""Dev seed: generate a synthetic MT5 statement and ingest it via the upload endpoint.

Run from inside the `api` container or from the backend dir with deps installed.

    uv run python ../scripts/seed.py                       # dev
    docker compose exec api python /app/scripts/seed.py    # in-container
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

import httpx  # noqa: E402

from fund_intel.synthetic.generator import generate_mt5_html  # noqa: E402

API = "http://127.0.0.1:8000/api"
SAMPLE_PATH = BACKEND / "test_statement.html"


def _generate() -> Path:
    html = generate_mt5_html(n_trades=120, seed=1)
    SAMPLE_PATH.write_text(html, encoding="utf-8")
    return SAMPLE_PATH


async def _upload(path: Path) -> None:
    async with httpx.AsyncClient(timeout=30) as client:
        with path.open("rb") as f:
            resp = await client.post(
                f"{API}/upload",
                files={"file": (path.name, f, "text/html")},
            )
    if resp.status_code == 409:
        print("already seeded (duplicate sha256) — nothing to do")
        return
    resp.raise_for_status()
    print("seeded:", resp.json())


def main() -> None:
    path = _generate()
    asyncio.run(_upload(path))


if __name__ == "__main__":
    main()
