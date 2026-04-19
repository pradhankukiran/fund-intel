"""Tear sheet endpoints: preview HTML and download PDF."""

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_db
from ..metrics.engine import MetricsEngine
from ..models import DailySnapshot, DataSource, Trade
from ..ratelimit import limiter
from ..schemas import TearSheetPreview
from ..tearsheet.generator import generate_tearsheet_html, generate_tearsheet_pdf

router = APIRouter(tags=["tearsheet"])


async def _build_engine(db: AsyncSession, source_id: int) -> tuple[MetricsEngine, str]:
    """Load data and build MetricsEngine. Returns (engine, filename)."""
    src = await db.execute(select(DataSource).where(DataSource.id == source_id))
    source = src.scalar_one_or_none()
    if not source:
        raise HTTPException(404, f"Source {source_id} not found")

    result = await db.execute(
        select(Trade).where(Trade.source_id == source_id).order_by(Trade.close_time)
    )
    trades = result.scalars().all()
    if not trades:
        raise HTTPException(404, f"No trades for source {source_id}")

    trades_df = pd.DataFrame(
        [
            {
                "id": t.id,
                "symbol": t.symbol,
                "asset_class": t.asset_class,
                "direction": t.direction,
                "volume": t.volume,
                "profit": t.profit,
                "open_time": t.open_time,
                "close_time": t.close_time,
                "strategy_tag": t.strategy_tag,
            }
            for t in trades
        ]
    )

    snap_result = await db.execute(
        select(DailySnapshot)
        .where(DailySnapshot.source_id == source_id)
        .order_by(DailySnapshot.date)
    )
    snaps = snap_result.scalars().all()
    snaps_df = (
        pd.DataFrame(
            [
                {
                    "date": s.date,
                    "equity": s.equity,
                    "balance": s.balance,
                    "daily_pnl": s.daily_pnl,
                }
                for s in snaps
            ]
        )
        if snaps
        else pd.DataFrame()
    )

    engine = MetricsEngine(trades_df, snaps_df)
    return engine, source.filename


@router.get("/tearsheet/preview", response_model=TearSheetPreview)
@limiter.limit("20/minute")
async def tearsheet_preview(
    request: Request,
    source_id: int = Query(..., description="Data source ID"),
    db: AsyncSession = Depends(get_db),
):
    engine, filename = await _build_engine(db, source_id)
    html = generate_tearsheet_html(engine, filename)
    return TearSheetPreview(html=html)


@router.get("/tearsheet/download")
@limiter.limit("10/minute")
async def tearsheet_download(
    request: Request,
    source_id: int = Query(..., description="Data source ID"),
    db: AsyncSession = Depends(get_db),
):
    engine, filename = await _build_engine(db, source_id)
    pdf_bytes = generate_tearsheet_pdf(engine, filename)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="tearsheet_{source_id}.pdf"'},
    )
