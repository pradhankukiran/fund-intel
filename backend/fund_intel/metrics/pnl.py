"""PnL attribution by symbol, strategy, and time period."""

import pandas as pd


def pnl_by_group(trades_df: pd.DataFrame, group_col: str) -> list[dict]:
    """Group trades by column, compute PnL, count, win rate per group.

    Returns list of dicts with: group, pnl, trade_count, win_rate, trade_ids.
    """
    results = []
    for name, group in trades_df.groupby(group_col):
        wins = group[group["profit"] > 0]
        results.append(
            {
                "group": str(name),
                "pnl": float(group["profit"].sum()),
                "trade_count": len(group),
                "win_rate": float(len(wins) / len(group)) if len(group) > 0 else 0.0,
                "trade_ids": group["id"].tolist(),
            }
        )
    return sorted(results, key=lambda x: x["pnl"], reverse=True)


def pnl_by_period(
    trades_df: pd.DataFrame, period: str = "M"
) -> list[dict]:
    """Group trades by time period (D/W/M/Y). Use close_time."""
    df = trades_df.copy()
    df = df.dropna(subset=["close_time"])
    df["period"] = pd.to_datetime(df["close_time"]).dt.to_period(period).astype(str)
    return pnl_by_group(df, "period")
