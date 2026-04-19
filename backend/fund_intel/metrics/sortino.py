"""Sortino ratio calculation."""

import numpy as np
import pandas as pd


def sortino_ratio(daily_returns: pd.Series, rf: float = 0.0) -> float:
    """Compute annualized Sortino ratio.

    Formula: (mean(R - rf) / downside_std) * sqrt(252)
    Downside std is the square root of the mean of squared negative deviations
    over ALL observations (not just the negative ones).
    Returns 0.0 if downside_std is 0 or series is empty.
    """
    if daily_returns.empty:
        return 0.0

    excess = daily_returns - rf / 252
    # Use np.minimum to get the downside component of ALL returns.
    # Positive excess returns contribute 0 to downside risk; negative ones
    # contribute their squared value.  Dividing by the total number of
    # observations (not just the count of negatives) gives the correct
    # downside deviation.
    downside = np.minimum(excess, 0)
    downside_std = float(np.sqrt(np.mean(downside**2)))

    if downside_std == 0.0:
        return 0.0

    result = float((excess.mean() / downside_std) * np.sqrt(252))
    return 0.0 if np.isnan(result) or np.isinf(result) else result
