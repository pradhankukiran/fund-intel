"""Metrics endpoints: summary, equity curve, PnL attribution, exposure, drift."""

import logging

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..audit.tracer import AuditTracer
from ..db import get_db
from ..drift.detector import detect_drift
from ..metrics.concentration import asset_class_breakdown
from ..metrics.engine import MetricsEngine
from ..models import DailySnapshot, Trade
from ..schemas import (
    AssetClassBreakdownItem,
    DriftAlert,
    EquityCurvePoint,
    ExposureItem,
    MetricsSummary,
    PnlAttributionItem,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["metrics"])

# Hard cap on rows pulled for metrics computation; above this we log a warning
# so operators can consider archival / date-range filters.
_METRICS_ROW_CAP = 50_000


async def _load_trades(db: AsyncSession, source_id: int) -> pd.DataFrame:
    """Load trades for a source_id into a DataFrame, capped at _METRICS_ROW_CAP rows."""
    result = await db.execute(
        select(Trade)
        .where(Trade.source_id == source_id)
        .order_by(Trade.close_time)
        .limit(_METRICS_ROW_CAP + 1)
    )
    trades = result.scalars().all()
    if len(trades) > _METRICS_ROW_CAP:
        logger.warning(
            "source_id=%s exceeds _METRICS_ROW_CAP=%d; truncating (metrics are approximate)",
            source_id,
            _METRICS_ROW_CAP,
        )
        trades = trades[:_METRICS_ROW_CAP]
    if not trades:
        return pd.DataFrame()

    records = []
    for t in trades:
        records.append(
            {
                "id": t.id,
                "ticket": t.ticket,
                "symbol": t.symbol,
                "asset_class": t.asset_class,
                "direction": t.direction,
                "volume": t.volume,
                "open_time": t.open_time,
                "close_time": t.close_time,
                "open_price": t.open_price,
                "close_price": t.close_price,
                "commission": t.commission,
                "swap": t.swap,
                "profit": t.profit,
                "strategy_tag": t.strategy_tag,
            }
        )
    return pd.DataFrame(records)


async def _load_snapshots(db: AsyncSession, source_id: int) -> pd.DataFrame:
    """Load daily snapshots for a source_id into a DataFrame (capped)."""
    result = await db.execute(
        select(DailySnapshot)
        .where(DailySnapshot.source_id == source_id)
        .order_by(DailySnapshot.date)
        .limit(_METRICS_ROW_CAP + 1)
    )
    snapshots = result.scalars().all()
    if len(snapshots) > _METRICS_ROW_CAP:
        logger.warning(
            "source_id=%s snapshots exceeds _METRICS_ROW_CAP=%d; truncating",
            source_id,
            _METRICS_ROW_CAP,
        )
        snapshots = snapshots[:_METRICS_ROW_CAP]
    if not snapshots:
        return pd.DataFrame()

    records = []
    for s in snapshots:
        records.append(
            {
                "date": s.date,
                "equity": s.equity,
                "balance": s.balance,
                "daily_pnl": s.daily_pnl,
            }
        )
    return pd.DataFrame(records)


async def _build_engine(
    db: AsyncSession, source_id: int
) -> tuple[MetricsEngine, pd.DataFrame, pd.DataFrame]:
    """Load data and construct a MetricsEngine. Returns (engine, trades_df, snapshots_df)."""
    trades_df = await _load_trades(db, source_id)
    snapshots_df = await _load_snapshots(db, source_id)
    if trades_df.empty:
        raise HTTPException(404, f"No trades found for source_id={source_id}")
    engine = MetricsEngine(trades_df, snapshots_df)
    return engine, trades_df, snapshots_df


@router.get("/metrics/summary", response_model=MetricsSummary)
async def metrics_summary(
    source_id: int = Query(..., description="Data source ID"),
    db: AsyncSession = Depends(get_db),
):
    engine, trades_df, _ = await _build_engine(db, source_id)
    s = engine.summary()

    # Extract max drawdown dates from engine's risk_metrics
    risk = engine.risk_metrics()
    mdd_info = risk.get("max_drawdown", {})

    peak_date = mdd_info.get("peak_date") if isinstance(mdd_info, dict) else None
    trough_date = mdd_info.get("trough_date") if isinstance(mdd_info, dict) else None

    pf = s["profit_factor"]
    return MetricsSummary(
        total_trades=s["total_trades"],
        total_pnl=round(s["total_pnl"], 2),
        win_rate=round(s["win_rate"], 4),
        avg_win=round(s["avg_win"], 2),
        avg_loss=round(s["avg_loss"], 2),
        profit_factor=None if pf in (float("inf"), float("-inf")) else round(pf, 4),
        sharpe_ratio=round(s["sharpe"], 4),
        sortino_ratio=round(s["sortino"], 4),
        max_drawdown_pct=round(s["max_drawdown"], 4),
        max_drawdown_peak_date=_iso_date(peak_date),
        max_drawdown_trough_date=_iso_date(trough_date),
        annualized_volatility=round(s["annualized_vol"], 4),
        calmar_ratio=round(s["calmar_ratio"], 4),
        expectancy=round(s["expectancy"], 2),
    )


def _iso_date(value) -> str | None:
    """Stringify a date/Timestamp as YYYY-MM-DD; None passthrough."""
    if value is None:
        return None
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    return str(value)[:10]


@router.get("/metrics/equity-curve", response_model=list[EquityCurvePoint])
async def equity_curve(
    source_id: int = Query(..., description="Data source ID"),
    db: AsyncSession = Depends(get_db),
):
    engine, _, snapshots_df = await _build_engine(db, source_id)
    curve = engine.equity_curve()

    if not curve:
        return []

    # Map engine output to EquityCurvePoint schema
    # Engine returns: date, equity, peak, drawdown, drawdown_pct
    # We also need balance from snapshots
    balance_map = {}
    if not snapshots_df.empty:
        for _, row in snapshots_df.iterrows():
            balance_map[str(row["date"])] = float(row["balance"])

    points = []
    for pt in curve:
        date_str = str(pt["date"])
        points.append(
            EquityCurvePoint(
                date=date_str,
                equity=round(pt["equity"], 2),
                balance=round(balance_map.get(date_str, pt["equity"]), 2),
                drawdown_pct=round(pt["drawdown_pct"], 6),
            )
        )
    return points


@router.get("/metrics/pnl-attribution", response_model=list[PnlAttributionItem])
async def pnl_attribution(
    source_id: int = Query(..., description="Data source ID"),
    by: str = Query(
        "symbol", description="Group by: symbol, strategy, asset_class, period:M, period:W"
    ),
    db: AsyncSession = Depends(get_db),
):
    engine, _, _ = await _build_engine(db, source_id)
    items = engine.pnl_attribution(by=by)

    # Record an audit row per group so /api/audit/{metric_id} can surface trade lineage.
    for item in items:
        try:
            await AuditTracer.record(
                db,
                source_id=source_id,
                metric_name=f"pnl_attribution:{by}:{item['group']}",
                metric_value=float(item["pnl"]),
                trade_ids=list(item.get("trade_ids", [])),
                parameters={"group_by": by, "group": item["group"]},
            )
        except ValueError as exc:
            logger.warning("audit skip for group=%s: %s", item.get("group"), exc)
    await db.commit()

    return [
        PnlAttributionItem(
            group=item["group"],
            pnl=round(item["pnl"], 2),
            trade_count=item["trade_count"],
            win_rate=round(item["win_rate"], 4),
            trade_ids=item["trade_ids"],
        )
        for item in items
    ]


@router.get("/metrics/asset-class-breakdown", response_model=list[AssetClassBreakdownItem])
async def asset_class_breakdown_endpoint(
    source_id: int = Query(..., description="Data source ID"),
    db: AsyncSession = Depends(get_db),
):
    trades_df = await _load_trades(db, source_id)
    if trades_df.empty:
        raise HTTPException(404, f"No trades found for source_id={source_id}")
    breakdown = asset_class_breakdown(trades_df)
    return [
        AssetClassBreakdownItem(
            asset_class=item["asset_class"],
            pnl=round(float(item["pnl"]), 2),
            trade_count=int(item["trade_count"]),
            pct_of_total=round(float(item["pct_of_total"]), 4),
        )
        for item in breakdown
    ]


@router.get("/metrics/exposure", response_model=list[ExposureItem])
async def exposure(
    source_id: int = Query(..., description="Data source ID"),
    db: AsyncSession = Depends(get_db),
):
    engine, trades_df, _ = await _build_engine(db, source_id)
    items = engine.exposure()

    # Compute total absolute PnL for weight calculation
    total_abs_pnl = sum(item["abs_pnl"] for item in items) if items else 1.0
    if total_abs_pnl == 0:
        total_abs_pnl = 1.0

    return [
        ExposureItem(
            group=item["group"],
            weight=round(item["abs_pnl"] / total_abs_pnl, 4),
            pnl=round(item["pnl"], 2),
            trade_count=item["trade_count"],
        )
        for item in items
    ]


@router.get("/metrics/drift", response_model=list[DriftAlert])
async def drift(
    source_id: int = Query(..., description="Data source ID"),
    lookback_days: int = Query(90, description="Lookback period in days for recent window"),
    db: AsyncSession = Depends(get_db),
):
    trades_df = await _load_trades(db, source_id)
    if trades_df.empty:
        raise HTTPException(404, f"No trades found for source_id={source_id}")

    alerts = detect_drift(trades_df, lookback_days=lookback_days)

    return [
        DriftAlert(
            metric=a["metric"],
            description=a["description"],
            current_value=a["current_value"],
            baseline_value=a["baseline_value"],
            change_pct=a["change_pct"],
            severity=a["severity"],
        )
        for a in alerts
    ]
