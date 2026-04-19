"""Drawdown calculations for equity curves."""

import numpy as np
import pandas as pd


def compute_drawdown_series(equity_series: pd.Series) -> pd.DataFrame:
    """Compute drawdown series from an equity curve.

    Returns DataFrame with columns: date, equity, peak, drawdown, drawdown_pct.
    """
    df = pd.DataFrame({"equity": equity_series.values}, index=equity_series.index)
    df["peak"] = df["equity"].cummax()
    df["drawdown"] = df["equity"] - df["peak"]
    df["drawdown_pct"] = (df["drawdown"] / df["peak"]).where(df["peak"] != 0, 0.0)
    df = df.reset_index()
    df.columns = ["date", "equity", "peak", "drawdown", "drawdown_pct"]
    return df


def max_drawdown(equity_series: pd.Series) -> dict:
    """Compute the maximum drawdown and its peak/trough/recovery dates.

    Returns dict with: max_drawdown_pct, peak_date, trough_date, recovery_date (or None).
    """
    if equity_series.empty:
        return {
            "max_drawdown_pct": 0.0,
            "peak_date": None,
            "trough_date": None,
            "recovery_date": None,
        }

    dd_df = compute_drawdown_series(equity_series)

    if np.isclose(dd_df["drawdown_pct"].min(), 0.0):
        return {
            "max_drawdown_pct": 0.0,
            "peak_date": None,
            "trough_date": None,
            "recovery_date": None,
        }

    trough_idx = dd_df["drawdown_pct"].idxmin()
    trough_row = dd_df.loc[trough_idx]
    max_dd_pct = float(trough_row["drawdown_pct"])
    trough_date = trough_row["date"]

    # Find the peak date: last date before trough where equity ~= peak
    pre_trough = dd_df.loc[:trough_idx]
    peak_level_pre = float(pre_trough["peak"].iloc[-1])
    peak_rows = pre_trough[np.isclose(pre_trough["equity"], peak_level_pre)]
    peak_date = peak_rows["date"].iloc[-1] if not peak_rows.empty else pre_trough["date"].iloc[0]

    # Find recovery date: first date after trough where equity >= peak level
    peak_level = float(trough_row["peak"])
    post_trough = dd_df.loc[trough_idx:]
    recovered = post_trough[post_trough["equity"] >= peak_level]
    recovery_date = recovered["date"].iloc[0] if not recovered.empty else None

    return {
        "max_drawdown_pct": max_dd_pct,
        "peak_date": peak_date,
        "trough_date": trough_date,
        "recovery_date": recovery_date,
    }


def current_drawdown(equity_series: pd.Series) -> float:
    """Return the current drawdown percentage (last value vs. peak)."""
    if equity_series.empty:
        return 0.0
    peak = equity_series.cummax().iloc[-1]
    if np.isclose(peak, 0.0):
        return 0.0
    return float((equity_series.iloc[-1] - peak) / peak)
