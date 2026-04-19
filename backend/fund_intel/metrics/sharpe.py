"""Sharpe ratio calculation."""

import numpy as np
import pandas as pd


def sharpe_ratio(daily_returns: pd.Series, rf: float = 0.0) -> float:
    """Compute annualized Sharpe ratio.

    Formula: (mean(R - rf) / std(R)) * sqrt(252)
    Returns 0.0 if standard deviation is 0 or series is empty.
    """
    if daily_returns.empty:
        return 0.0

    excess = daily_returns - rf / 252
    std = float(excess.std())

    if std == 0.0 or np.isnan(std):
        return 0.0

    result = float((excess.mean() / std) * np.sqrt(252))
    return 0.0 if np.isnan(result) or np.isinf(result) else result
