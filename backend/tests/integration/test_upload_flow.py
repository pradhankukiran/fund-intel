from pathlib import Path

import pytest
from httpx import AsyncClient

FIXTURE = Path(__file__).resolve().parents[2] / "test_statement.html"


@pytest.fixture
def mt5_bytes() -> bytes:
    if not FIXTURE.exists():
        pytest.skip("generate fixture first: uv run python scripts/generate_synthetic.py")
    return FIXTURE.read_bytes()


@pytest.mark.asyncio
async def test_upload_roundtrip(client: AsyncClient, mt5_bytes: bytes) -> None:
    r = await client.post(
        "/api/upload",
        files={"file": ("statement.html", mt5_bytes, "text/html")},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["trade_count"] > 0
    source_id = body["source_id"]

    # Duplicate upload same bytes → 409
    r2 = await client.post(
        "/api/upload",
        files={"file": ("statement.html", mt5_bytes, "text/html")},
    )
    assert r2.status_code == 409

    # Source now listed
    r3 = await client.get("/api/sources")
    assert r3.status_code == 200
    sources = r3.json()
    assert any(s["id"] == source_id for s in sources)


@pytest.mark.asyncio
async def test_upload_rejects_unsupported_extension(client: AsyncClient) -> None:
    r = await client.post(
        "/api/upload",
        files={"file": ("bad.exe", b"garbage", "application/octet-stream")},
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_upload_parse_failure_leaves_no_rows(client: AsyncClient) -> None:
    """Parse failure must NOT leak a DataSource row or a file on disk."""
    r = await client.post(
        "/api/upload",
        files={"file": ("gibberish.html", b"<html><body>nope</body></html>", "text/html")},
    )
    assert r.status_code == 422

    r2 = await client.get("/api/sources")
    assert r2.status_code == 200
    assert r2.json() == []
