"""Concentration and exposure metrics."""

import numpy as np
import pandas as pd


def hhi(weights: pd.Series) -> float:
    """Compute Herfindahl-Hirschman Index (sum of squared weights).

    A value of 1.0 indicates perfect concentration (single asset).
    A value near 1/N indicates equal distribution across N assets.

    If the weights do not already sum to 1, they are normalized first
    (using absolute values to handle negative PnL).  An empty series
    returns 0.0.
    """
    if weights.empty or len(weights) == 0:
        return 0.0

    abs_weights = weights.abs()
    total = abs_weights.sum()

    if np.isclose(total, 0.0):
        return 0.0

    normalized = abs_weights / total
    return float((normalized**2).sum())


def top_n_exposure(
    trades_df: pd.DataFrame,
    n: int = 5,
    group_col: str = "symbol",
) -> list[dict]:
    """Return top N groups by absolute PnL.

    Returns list of dicts with: group, pnl, abs_pnl, trade_count, trade_ids.
    """
    if trades_df.empty:
        return []

    results = []
    for name, group in trades_df.groupby(group_col):
        pnl = float(group["profit"].sum())
        results.append(
            {
                "group": str(name),
                "pnl": pnl,
                "abs_pnl": abs(pnl),
                "trade_count": len(group),
                "trade_ids": group["id"].tolist(),
            }
        )

    results.sort(key=lambda x: x["abs_pnl"], reverse=True)
    return results[:n]


def asset_class_breakdown(trades_df: pd.DataFrame) -> list[dict]:
    """Breakdown of PnL by asset_class.

    Returns list of dicts with: asset_class, pnl, trade_count, pct_of_total, trade_ids.
    """
    if trades_df.empty:
        return []

    total_pnl = float(trades_df["profit"].sum())
    results = []

    for name, group in trades_df.groupby("asset_class"):
        group_pnl = float(group["profit"].sum())
        results.append(
            {
                "asset_class": str(name),
                "pnl": group_pnl,
                "trade_count": len(group),
                "pct_of_total": (group_pnl / total_pnl) if total_pnl != 0 else 0.0,
                "trade_ids": group["id"].tolist(),
            }
        )

    return sorted(results, key=lambda x: abs(x["pnl"]), reverse=True)
