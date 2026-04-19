"""MetricsEngine orchestrator — computes all fund metrics from trades and snapshots."""

import numpy as np
import pandas as pd

from .concentration import asset_class_breakdown, hhi, top_n_exposure
from .drawdown import compute_drawdown_series, current_drawdown, max_drawdown
from .pnl import pnl_by_group, pnl_by_period
from .sharpe import sharpe_ratio
from .sortino import sortino_ratio
from .volatility import annualized_volatility, rolling_volatility


class MetricsEngine:
    """Orchestrates metric computation across all modules.

    Parameters
    ----------
    trades_df : pd.DataFrame
        Trade records with columns: id, symbol, strategy, asset_class,
        profit, close_time, etc.
    snapshots_df : pd.DataFrame
        Daily portfolio snapshots with columns: date, equity.
    """

    def __init__(
        self,
        trades_df: pd.DataFrame,
        snapshots_df: pd.DataFrame,
        risk_free_rate: float = 0.0,
    ) -> None:
        # --- Column validation ---
        required_trade_cols = {"profit", "symbol", "close_time"}
        missing_trade = required_trade_cols - set(trades_df.columns)
        if missing_trade:
            raise ValueError(f"trades_df missing required columns: {missing_trade}")

        required_snapshot_cols = {"date", "equity"}
        missing_snap = required_snapshot_cols - set(snapshots_df.columns)
        if missing_snap:
            raise ValueError(f"snapshots_df missing required columns: {missing_snap}")

        # Engine is read-only over these DataFrames; no need to copy and
        # double memory on large accounts.
        self.trades_df = trades_df
        self.snapshots_df = snapshots_df
        self.risk_free_rate = risk_free_rate

        # Pre-compute equity series and daily returns
        self._equity_series = self._build_equity_series()
        self._daily_returns = self._build_daily_returns()

    def _build_equity_series(self) -> pd.Series:
        """Build equity series from snapshots, indexed by date."""
        if self.snapshots_df.empty:
            return pd.Series(dtype=float)
        df = self.snapshots_df.sort_values("date")
        return pd.Series(df["equity"].values, index=pd.to_datetime(df["date"]))

    def _build_daily_returns(self) -> pd.Series:
        """Compute daily returns from equity series."""
        if self._equity_series.empty or len(self._equity_series) < 2:
            return pd.Series(dtype=float)
        returns = self._equity_series.pct_change().dropna()
        # Filter out inf/-inf and extreme values from zero-balance days
        returns = returns.replace([np.inf, -np.inf], np.nan).dropna()
        return returns

    def summary(self) -> dict:
        """Compute full summary of fund performance.

        Returns dict with: total_trades, total_pnl, win_rate, avg_win,
        avg_loss, profit_factor, sharpe, sortino, max_drawdown,
        annualized_vol, calmar_ratio, expectancy, trade_ids.
        """
        df = self.trades_df

        total_trades = len(df)
        trade_ids = df["id"].tolist() if not df.empty else []
        total_pnl = float(df["profit"].sum()) if not df.empty else 0.0

        winners = df[df["profit"] > 0] if not df.empty else pd.DataFrame()
        losers = df[df["profit"] < 0] if not df.empty else pd.DataFrame()

        win_rate = float(len(winners) / total_trades) if total_trades > 0 else 0.0
        avg_win = float(winners["profit"].mean()) if not winners.empty else 0.0
        avg_loss = float(losers["profit"].mean()) if not losers.empty else 0.0

        gross_profit = float(winners["profit"].sum()) if not winners.empty else 0.0
        gross_loss = abs(float(losers["profit"].sum())) if not losers.empty else 0.0
        profit_factor = (gross_profit / gross_loss) if gross_loss != 0 else float("inf")

        sr = sharpe_ratio(self._daily_returns, rf=self.risk_free_rate)
        so = sortino_ratio(self._daily_returns, rf=self.risk_free_rate)

        mdd = max_drawdown(self._equity_series)
        max_dd_pct = mdd["max_drawdown_pct"]

        ann_vol = annualized_volatility(self._daily_returns)

        # Calmar ratio: annualized return / abs(max drawdown)
        if not self._equity_series.empty and len(self._equity_series) >= 2:
            total_return = (
                self._equity_series.iloc[-1] / self._equity_series.iloc[0]
            ) - 1
            n_days = (self._equity_series.index[-1] - self._equity_series.index[0]).days
            ann_return = (
                ((1 + total_return) ** (365 / n_days) - 1) if n_days > 0 else 0.0
            )
            # A zero drawdown means infinite risk-adjusted return, not zero
            calmar = (ann_return / abs(max_dd_pct)) if max_dd_pct != 0 else float("inf")
        else:
            calmar = 0.0

        # Expectancy: avg_win * win_rate + avg_loss * (1 - win_rate)
        expectancy = (avg_win * win_rate) + (avg_loss * (1 - win_rate))

        return {
            "total_trades": total_trades,
            "total_pnl": total_pnl,
            "win_rate": win_rate,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            "profit_factor": profit_factor,
            "sharpe": sr,
            "sortino": so,
            "max_drawdown": max_dd_pct,
            "annualized_vol": ann_vol,
            "calmar_ratio": calmar,
            "expectancy": expectancy,
            "trade_ids": trade_ids,
        }

    def equity_curve(self) -> list[dict]:
        """Return the equity curve with drawdown overlay.

        Returns list of dicts with: date, equity, peak, drawdown, drawdown_pct.
        """
        if self._equity_series.empty:
            return []

        dd_df = compute_drawdown_series(self._equity_series)
        dd_df["date"] = dd_df["date"].astype(str)
        return dd_df.to_dict(orient="records")

    def pnl_attribution(self, by: str = "symbol") -> list[dict]:
        """Attribute PnL by the given column (symbol, strategy, period, etc.).

        For period-based attribution pass 'period:M', 'period:W', etc.
        """
        if self.trades_df.empty:
            return []

        if by.startswith("period:"):
            period_code = by.split(":")[1] if ":" in by else "M"
            return pnl_by_period(self.trades_df, period=period_code)

        return pnl_by_group(self.trades_df, by)

    def exposure(self) -> list[dict]:
        """Return top exposures by symbol.

        Returns list of dicts with: group, pnl, abs_pnl, trade_count, trade_ids.
        """
        if self.trades_df.empty:
            return []
        return top_n_exposure(self.trades_df, n=5, group_col="symbol")

    def risk_metrics(self) -> dict:
        """Compute risk-focused metrics.

        Returns dict with: sharpe, sortino, max_drawdown, current_drawdown,
        annualized_vol, rolling_vol (latest), hhi, trade_ids.
        """
        sr = sharpe_ratio(self._daily_returns, rf=self.risk_free_rate)
        so = sortino_ratio(self._daily_returns, rf=self.risk_free_rate)
        mdd = max_drawdown(self._equity_series)
        cur_dd = current_drawdown(self._equity_series)
        ann_vol = annualized_volatility(self._daily_returns)

        roll_vol = rolling_volatility(self._daily_returns, window=21)
        latest_roll_vol = float(roll_vol.iloc[-1]) if not roll_vol.empty else 0.0

        # HHI by symbol weight (based on absolute PnL allocation)
        hhi_val = 0.0
        if not self.trades_df.empty:
            by_symbol = self.trades_df.groupby("symbol")["profit"].sum().abs()
            hhi_val = hhi(by_symbol)

        trade_ids = self.trades_df["id"].tolist() if not self.trades_df.empty else []

        return {
            "sharpe": sr,
            "sortino": so,
            "max_drawdown_pct": mdd["max_drawdown_pct"],
            "peak_date": str(mdd["peak_date"]),
            "trough_date": str(mdd["trough_date"]),
            "recovery_date": str(mdd["recovery_date"]) if mdd["recovery_date"] else None,
            "current_drawdown": cur_dd,
            "annualized_vol": ann_vol,
            "rolling_vol_latest": latest_roll_vol,
            "hhi": hhi_val,
            "trade_ids": trade_ids,
        }
