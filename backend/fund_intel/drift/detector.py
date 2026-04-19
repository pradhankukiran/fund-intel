"""Style drift detector: concentration shift, sector rotation, holding period change."""

import pandas as pd


def detect_drift(trades_df: pd.DataFrame, lookback_days: int = 90) -> list[dict]:
    """Compare recent period vs baseline. Returns list of drift alerts.
    Each alert: {metric, description, current_value, baseline_value, change_pct, severity}"""
    if trades_df.empty:
        return []

    df = trades_df.copy()
    df["close_time"] = pd.to_datetime(df["close_time"])
    cutoff = df["close_time"].max() - pd.Timedelta(days=lookback_days)
    recent = df[df["close_time"] >= cutoff]
    baseline = df[df["close_time"] < cutoff]

    if baseline.empty or recent.empty:
        return []

    alerts = []

    # 1. Concentration shift (HHI by symbol)
    def symbol_hhi(d):
        counts = d.groupby("symbol").size()
        weights = counts / counts.sum()
        return float((weights**2).sum())

    hhi_recent = symbol_hhi(recent)
    hhi_baseline = symbol_hhi(baseline)
    if hhi_baseline > 0:
        change = (hhi_recent - hhi_baseline) / hhi_baseline * 100
        if abs(change) > 20:
            alerts.append(
                {
                    "metric": "concentration_hhi",
                    "description": f"Symbol concentration {'increased' if change > 0 else 'decreased'} by {abs(change):.1f}%",
                    "current_value": round(hhi_recent, 4),
                    "baseline_value": round(hhi_baseline, 4),
                    "change_pct": round(change, 1),
                    "severity": "high" if abs(change) > 50 else "medium",
                }
            )

    # 2. Sector/asset class rotation
    def asset_dist(d):
        counts = d.groupby("asset_class").size()
        return counts / counts.sum()

    dist_recent = asset_dist(recent)
    dist_baseline = asset_dist(baseline)
    for ac in set(list(dist_recent.index) + list(dist_baseline.index)):
        r = dist_recent.get(ac, 0)
        b = dist_baseline.get(ac, 0)
        if b > 0.05:  # only flag if was meaningful
            change = (r - b) / b * 100
            if abs(change) > 30:
                alerts.append(
                    {
                        "metric": f"asset_rotation_{ac}",
                        "description": f"{ac} allocation {'increased' if change > 0 else 'decreased'} from {b:.1%} to {r:.1%}",
                        "current_value": round(float(r), 4),
                        "baseline_value": round(float(b), 4),
                        "change_pct": round(change, 1),
                        "severity": "medium" if abs(change) < 50 else "high",
                    }
                )

    # 3. Average holding period change
    def avg_holding(d):
        d = d.copy()
        d["open_time"] = pd.to_datetime(d["open_time"])
        d["close_time"] = pd.to_datetime(d["close_time"])
        durations = (d["close_time"] - d["open_time"]).dt.total_seconds() / 3600
        return float(durations.mean())

    hold_recent = avg_holding(recent)
    hold_baseline = avg_holding(baseline)
    if hold_baseline > 0:
        change = (hold_recent - hold_baseline) / hold_baseline * 100
        if abs(change) > 25:
            alerts.append(
                {
                    "metric": "holding_period",
                    "description": f"Avg holding period {'increased' if change > 0 else 'decreased'} from {hold_baseline:.1f}h to {hold_recent:.1f}h",
                    "current_value": round(hold_recent, 2),
                    "baseline_value": round(hold_baseline, 2),
                    "change_pct": round(change, 1),
                    "severity": "low" if abs(change) < 50 else "medium",
                }
            )

    return sorted(alerts, key=lambda x: abs(x["change_pct"]), reverse=True)
