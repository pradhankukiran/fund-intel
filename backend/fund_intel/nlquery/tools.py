"""Claude tool definitions and handler functions for NL query system."""

import pandas as pd
from sqlalchemy import select

from ..db import SyncSessionLocal
from ..drift.detector import detect_drift
from ..metrics.concentration import asset_class_breakdown
from ..metrics.engine import MetricsEngine
from ..models import DailySnapshot, Trade

# Max trade_ids we expose per attribution group back to Claude.
# Beyond this we mark `trade_ids_truncated: true` so the model knows not to enumerate.
_MAX_TRADE_IDS_PER_GROUP = 100

# ---------------------------------------------------------------------------
# Data loaders (synchronous)
# ---------------------------------------------------------------------------


def _load_trades_sync(source_id: int) -> pd.DataFrame:
    with SyncSessionLocal() as session:
        result = session.execute(
            select(Trade)
            .where(Trade.source_id == source_id)
            .order_by(Trade.close_time)
        )
        trades = result.scalars().all()
        if not trades:
            return pd.DataFrame()
        return pd.DataFrame(
            [
                {
                    "id": t.id,
                    "ticket": t.ticket,
                    "symbol": t.symbol,
                    "asset_class": t.asset_class,
                    "direction": t.direction,
                    "volume": t.volume,
                    "open_time": t.open_time,
                    "close_time": t.close_time,
                    "profit": t.profit,
                    "strategy_tag": t.strategy_tag,
                }
                for t in trades
            ]
        )


def _load_snapshots_sync(source_id: int) -> pd.DataFrame:
    with SyncSessionLocal() as session:
        result = session.execute(
            select(DailySnapshot)
            .where(DailySnapshot.source_id == source_id)
            .order_by(DailySnapshot.date)
        )
        snaps = result.scalars().all()
        if not snaps:
            return pd.DataFrame()
        return pd.DataFrame(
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


# ---------------------------------------------------------------------------
# Tool handler functions
# ---------------------------------------------------------------------------


def handle_get_pnl_attribution(
    source_id: int, group_by: str = "symbol"
) -> dict:
    """Compute PnL attribution grouped by the requested dimension."""
    trades_df = _load_trades_sync(source_id)
    snapshots_df = _load_snapshots_sync(source_id)

    if trades_df.empty:
        return {"error": "No trades found for this source", "source_trade_ids": []}

    engine = MetricsEngine(trades_df, snapshots_df)
    attribution = engine.pnl_attribution(by=group_by)

    all_trade_ids: list[int] = []
    for item in attribution:
        ids = item.get("trade_ids", [])
        all_trade_ids.extend(ids)
        if len(ids) > _MAX_TRADE_IDS_PER_GROUP:
            item["trade_ids"] = ids[:_MAX_TRADE_IDS_PER_GROUP]
            item["trade_ids_truncated"] = True
            item["trade_ids_total"] = len(ids)

    return {
        "group_by": group_by,
        "attribution": attribution,
        "total_pnl": float(trades_df["profit"].sum()),
        "total_trades": len(trades_df),
        "source_trade_ids": all_trade_ids,
    }


def handle_get_risk_metrics(source_id: int) -> dict:
    """Compute risk-focused metrics for the data source."""
    trades_df = _load_trades_sync(source_id)
    snapshots_df = _load_snapshots_sync(source_id)

    if trades_df.empty:
        return {"error": "No trades found for this source", "source_trade_ids": []}

    engine = MetricsEngine(trades_df, snapshots_df)
    risk = engine.risk_metrics()
    trade_ids = risk.pop("trade_ids", [])

    return {
        **risk,
        "source_trade_ids": trade_ids,
    }


def handle_get_exposure_concentration(source_id: int) -> dict:
    """Compute exposure concentration breakdown."""
    trades_df = _load_trades_sync(source_id)
    snapshots_df = _load_snapshots_sync(source_id)

    if trades_df.empty:
        return {"error": "No trades found for this source", "source_trade_ids": []}

    engine = MetricsEngine(trades_df, snapshots_df)
    exposure = engine.exposure()

    all_trade_ids: list[int] = []
    for item in exposure:
        all_trade_ids.extend(item.get("trade_ids", []))

    ac_breakdown = asset_class_breakdown(trades_df)

    return {
        "top_exposures": exposure,
        "asset_class_breakdown": ac_breakdown,
        "source_trade_ids": all_trade_ids,
    }


def handle_get_style_drift(
    source_id: int, lookback_days: int = 90
) -> dict:
    """Detect style drift by comparing recent vs baseline periods."""
    trades_df = _load_trades_sync(source_id)

    if trades_df.empty:
        return {"error": "No trades found for this source", "source_trade_ids": []}

    alerts = detect_drift(trades_df, lookback_days=lookback_days)
    trade_ids = trades_df["id"].tolist()

    return {
        "lookback_days": lookback_days,
        "alerts": alerts,
        "alert_count": len(alerts),
        "source_trade_ids": trade_ids,
    }


def handle_get_trades(
    source_id: int, symbol: str | None = None, limit: int = 20
) -> dict:
    """Retrieve individual trade records, optionally filtered by symbol."""
    trades_df = _load_trades_sync(source_id)

    if trades_df.empty:
        return {"error": "No trades found for this source", "source_trade_ids": []}

    if symbol:
        trades_df = trades_df[
            trades_df["symbol"].str.upper() == symbol.upper()
        ]

    # Take the most recent trades up to the limit
    limited = trades_df.tail(limit)
    trade_ids = limited["id"].tolist()

    # Convert to list of dicts for JSON serialization
    # Ensure datetime columns are converted to strings first
    df_copy = limited.copy()
    for col in df_copy.select_dtypes(include=["datetime64"]).columns:
        df_copy[col] = df_copy[col].astype(str)
    records = df_copy.to_dict(orient="records")

    return {
        "trades": records,
        "total_matching": len(trades_df),
        "returned": len(limited),
        "source_trade_ids": trade_ids,
    }


# ---------------------------------------------------------------------------
# Claude tool definitions
# ---------------------------------------------------------------------------

TOOLS: list[dict] = [
    {
        "name": "get_pnl_attribution",
        "description": (
            "Compute PnL (profit and loss) attribution for a data source. "
            "Returns PnL broken down by the requested grouping dimension "
            "(symbol, strategy, asset_class, or time period). Each group "
            "includes total PnL, trade count, win rate, and contributing trade IDs."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "source_id": {
                    "type": "integer",
                    "description": "The data source ID to analyze.",
                },
                "group_by": {
                    "type": "string",
                    "description": (
                        "Dimension to group PnL by. Use 'period:M' for monthly "
                        "or 'period:W' for weekly breakdowns."
                    ),
                    "enum": [
                        "symbol",
                        "strategy_tag",
                        "asset_class",
                        "period:M",
                        "period:W",
                    ],
                    "default": "symbol",
                },
            },
            "required": ["source_id"],
        },
    },
    {
        "name": "get_risk_metrics",
        "description": (
            "Compute risk metrics for a data source. Returns Sharpe ratio, "
            "Sortino ratio, maximum drawdown (with peak/trough dates), "
            "current drawdown, annualized volatility, latest rolling "
            "volatility, and Herfindahl-Hirschman Index (HHI) for "
            "concentration risk."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "source_id": {
                    "type": "integer",
                    "description": "The data source ID to analyze.",
                },
            },
            "required": ["source_id"],
        },
    },
    {
        "name": "get_exposure_concentration",
        "description": (
            "Compute exposure and concentration breakdown for a data source. "
            "Returns the top 5 symbol exposures by absolute PnL and an "
            "asset class breakdown showing each class's PnL, trade count, "
            "and percentage of total."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "source_id": {
                    "type": "integer",
                    "description": "The data source ID to analyze.",
                },
            },
            "required": ["source_id"],
        },
    },
    {
        "name": "get_style_drift",
        "description": (
            "Detect style drift by comparing recent trading activity against "
            "a historical baseline. Returns alerts for significant changes in "
            "concentration (HHI), asset class rotation, and average holding "
            "period. Each alert includes severity (low/medium/high) and "
            "percentage change."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "source_id": {
                    "type": "integer",
                    "description": "The data source ID to analyze.",
                },
                "lookback_days": {
                    "type": "integer",
                    "description": (
                        "Number of days to use as the 'recent' window. "
                        "Everything before this is the baseline."
                    ),
                    "default": 90,
                },
            },
            "required": ["source_id"],
        },
    },
    {
        "name": "get_trades",
        "description": (
            "Retrieve individual trade records for a data source. Can be "
            "filtered by symbol. Returns the most recent trades up to the "
            "limit, including ticket, symbol, direction, volume, open/close "
            "times, and profit for each trade."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "source_id": {
                    "type": "integer",
                    "description": "The data source ID to analyze.",
                },
                "symbol": {
                    "type": "string",
                    "description": "Optional symbol filter (case-insensitive).",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of trades to return.",
                    "default": 20,
                },
            },
            "required": ["source_id"],
        },
    },
]

# Mapping from tool name to handler function
TOOL_MAP: dict = {
    "get_pnl_attribution": handle_get_pnl_attribution,
    "get_risk_metrics": handle_get_risk_metrics,
    "get_exposure_concentration": handle_get_exposure_concentration,
    "get_style_drift": handle_get_style_drift,
    "get_trades": handle_get_trades,
}
