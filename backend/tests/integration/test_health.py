import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_is_ok(client: AsyncClient) -> None:
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_ready_reports_db_and_upload_dir(client: AsyncClient) -> None:
    r = await client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["checks"]["database"] == "ok"
    assert body["checks"]["upload_dir"] == "ok"
    # No key set in tests → this is allowed to be "missing"; key presence is soft.
    assert body["checks"]["anthropic_key"] in {"ok", "missing"}


@pytest.mark.asyncio
async def test_metrics_endpoint_exposes_prometheus_format(client: AsyncClient) -> None:
    r = await client.get("/metrics")
    assert r.status_code == 200
    assert "python_gc_objects_collected_total" in r.text
