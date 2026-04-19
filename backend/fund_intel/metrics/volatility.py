"""Volatility calculations."""

import numpy as np
import pandas as pd


def annualized_volatility(daily_returns: pd.Series) -> float:
    """Compute annualized volatility from daily returns.

    Formula: std(daily_returns) * sqrt(252)
    """
    if daily_returns.empty:
        return 0.0
    result = float(daily_returns.std() * np.sqrt(252))
    return 0.0 if np.isnan(result) or np.isinf(result) else result


def rolling_volatility(
    daily_returns: pd.Series, window: int = 21
) -> pd.Series:
    """Compute rolling annualized volatility.

    Formula: rolling_std(daily_returns, window) * sqrt(252)

    The initial (window - 1) values are NaN because the rolling window
    is not yet full; these are dropped from the result.
    """
    result = daily_returns.rolling(window=window).std() * np.sqrt(252)
    return result.dropna()
