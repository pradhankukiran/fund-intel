"""Generate synthetic MT5 HTML statements with KNOWN metrics for validation."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any

import numpy as np


# ---------------------------------------------------------------------------
# Symbol configuration
# ---------------------------------------------------------------------------

SYMBOLS: dict[str, dict[str, Any]] = {
    "EURUSD": {
        "base_price": 1.0850,
        "pip_size": 0.0001,
        "pip_value": 10.0,       # per 1.0 lot
        "volatility": 0.0005,
        "commission_per_lot": -3.50,
    },
    "GBPUSD": {
        "base_price": 1.2650,
        "pip_size": 0.0001,
        "pip_value": 10.0,
        "volatility": 0.0006,
        "commission_per_lot": -3.50,
    },
    "USDJPY": {
        "base_price": 149.50,
        "pip_size": 0.01,
        "pip_value": 6.67,
        "volatility": 0.08,
        "commission_per_lot": -3.50,
    },
    "XAUUSD": {
        "base_price": 2020.00,
        "pip_size": 0.01,
        "pip_value": 1.0,
        "volatility": 2.50,
        "commission_per_lot": -5.00,
    },
    "US30": {
        "base_price": 38500.0,
        "pip_size": 0.1,
        "pip_value": 0.10,
        "volatility": 40.0,
        "commission_per_lot": -4.00,
    },
    "NAS100": {
        "base_price": 17200.0,
        "pip_size": 0.1,
        "pip_value": 0.10,
        "volatility": 30.0,
        "commission_per_lot": -4.00,
    },
}

VOLUME_CHOICES = [0.01, 0.02, 0.03, 0.05, 0.10, 0.20, 0.30, 0.50, 1.00]


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

_HTML_HEAD = """\
<html>
<head>
<title>Statement: 12345678 - MetaTrader 5 - ICMarkets-MT5</title>
<style>
table { border-collapse: collapse; font-size: 10px; font-family: "Trebuchet MS", Arial; }
td, th { border: 1px solid #b0b0b0; padding: 2px 4px; text-align: right; }
th { background-color: #e0e0e0; }
.header { background-color: #c0c0c0; font-weight: bold; text-align: center; }
</style>
</head>
<body>
<div style="font-size: 10px; font-family: 'Trebuchet MS', Arial;">
<div><b>Account: 12345678</b></div>
<div><b>Name: Synthetic Test</b></div>
<div><b>Currency: USD</b></div>
<div><b>Leverage: 1:500</b></div>
<br/>
"""

_TABLE_HEADER = """\
<table>
<tr class="header"><td colspan="14">Deals</td></tr>
<tr>
<th>Time</th>
<th>Deal</th>
<th>Symbol</th>
<th>Type</th>
<th>Direction</th>
<th>Volume</th>
<th>Price</th>
<th>Order</th>
<th>Commission</th>
<th>Fee</th>
<th>Swap</th>
<th>Profit</th>
<th>Balance</th>
<th>Comment</th>
</tr>
"""

_HTML_TAIL = """\
</table>
</div>
</body>
</html>
"""


def _fmt_time(dt: datetime) -> str:
    return dt.strftime("%Y.%m.%d %H:%M:%S")


def _fmt_price(price: float, symbol: str) -> str:
    if symbol in ("EURUSD", "GBPUSD"):
        return f"{price:.5f}"
    if symbol == "USDJPY":
        return f"{price:.3f}"
    if symbol == "XAUUSD":
        return f"{price:.2f}"
    return f"{price:.1f}"


def _deal_row(
    time: str,
    deal_id: int,
    symbol: str,
    deal_type: str,
    direction: str,
    volume: str,
    price: str,
    order_id: int,
    commission: str,
    fee: str,
    swap: str,
    profit: str,
    balance: str,
    comment: str,
) -> str:
    return (
        "<tr>"
        f"<td>{time}</td>"
        f"<td>{deal_id}</td>"
        f"<td>{symbol}</td>"
        f"<td>{deal_type}</td>"
        f"<td>{direction}</td>"
        f"<td>{volume}</td>"
        f"<td>{price}</td>"
        f"<td>{order_id}</td>"
        f"<td>{commission}</td>"
        f"<td>{fee}</td>"
        f"<td>{swap}</td>"
        f"<td>{profit}</td>"
        f"<td>{balance}</td>"
        f"<td>{comment}</td>"
        "</tr>\n"
    )


# ---------------------------------------------------------------------------
# Core generator
# ---------------------------------------------------------------------------


def generate_mt5_html(
    seed: int = 42,
    num_trades: int = 200,
    start_balance: float = 10000.0,
) -> tuple[str, dict]:
    """Generate a synthetic MT5 HTML statement and its expected metrics.

    Parameters
    ----------
    seed : int
        Numpy random seed for full reproducibility.
    num_trades : int
        Number of round-trip trades to generate.
    start_balance : float
        Initial account balance (deposited).

    Returns
    -------
    tuple[str, dict]
        (html_string, expected_metrics_dict)
    """
    rng = np.random.default_rng(seed)

    # Time range: ~6 months starting 2024-01-02
    epoch_start = datetime(2024, 1, 2, 8, 0, 0)

    # Pre-generate trade parameters
    symbol_names = list(SYMBOLS.keys())
    symbol_indices = rng.integers(0, len(symbol_names), size=num_trades)
    directions = rng.choice(["buy", "sell"], size=num_trades)
    volume_indices = rng.integers(0, len(VOLUME_CHOICES), size=num_trades)
    hold_minutes = rng.integers(5, 480, size=num_trades)  # 5 min to 8 hours
    gap_minutes = rng.integers(10, 720, size=num_trades)  # gap between trades
    price_moves = rng.standard_normal(num_trades)          # z-scores
    swap_vals = rng.uniform(-2.0, 0.5, size=num_trades)

    # Build trades --------------------------------------------------------
    deal_id = 1
    order_id = 100000
    running_balance = start_balance
    current_time = epoch_start

    rows: list[str] = []
    trade_profits: list[float] = []
    # (close_time, profit) pairs for daily-returns / drawdown computation
    equity_snapshots: list[tuple[datetime, float]] = []

    # --- Initial deposit deal ---
    deposit_time = _fmt_time(epoch_start - timedelta(hours=1))
    rows.append(
        _deal_row(
            time=deposit_time,
            deal_id=deal_id,
            symbol="",
            deal_type="balance",
            direction="",
            volume="",
            price="",
            order_id=order_id,
            commission="0.00",
            fee="0.00",
            swap="0.00",
            profit=f"{start_balance:.2f}",
            balance=f"{running_balance:.2f}",
            comment="Initial deposit",
        )
    )
    deal_id += 1
    order_id += 1
    equity_snapshots.append((epoch_start - timedelta(hours=1), running_balance))

    for i in range(num_trades):
        sym_name = symbol_names[symbol_indices[i]]
        sym = SYMBOLS[sym_name]
        direction = str(directions[i])
        volume = VOLUME_CHOICES[volume_indices[i]]

        open_time = current_time + timedelta(minutes=int(gap_minutes[i]))
        close_time = open_time + timedelta(minutes=int(hold_minutes[i]))
        current_time = close_time

        # Price generation
        move = float(price_moves[i]) * sym["volatility"]
        open_price = sym["base_price"] + rng.uniform(-sym["volatility"] * 5, sym["volatility"] * 5)
        close_price = open_price + move

        # Profit calculation (simplified: pips * pip_value * volume)
        if direction == "buy":
            pips = (close_price - open_price) / sym["pip_size"]
        else:
            pips = (open_price - close_price) / sym["pip_size"]

        raw_profit = pips * sym["pip_value"] * volume
        commission = sym["commission_per_lot"] * volume * 2  # round-trip
        swap = round(float(swap_vals[i]) * volume, 2)
        net_profit = round(raw_profit + commission + swap, 2)

        running_balance += net_profit
        trade_profits.append(net_profit)
        equity_snapshots.append((close_time, running_balance))

        # Entry deal row (no P&L on entry)
        entry_direction = "in"
        exit_direction = "out"
        if direction == "buy":
            entry_type = "buy"
            exit_type = "sell"
        else:
            entry_type = "sell"
            exit_type = "buy"

        rows.append(
            _deal_row(
                time=_fmt_time(open_time),
                deal_id=deal_id,
                symbol=sym_name,
                deal_type=entry_type,
                direction=entry_direction,
                volume=f"{volume:.2f}",
                price=_fmt_price(open_price, sym_name),
                order_id=order_id,
                commission=f"{commission / 2:.2f}",
                fee="0.00",
                swap="0.00",
                profit="0.00",
                balance="",
                comment="",
            )
        )
        deal_id += 1

        # Exit deal row (P&L on exit)
        rows.append(
            _deal_row(
                time=_fmt_time(close_time),
                deal_id=deal_id,
                symbol=sym_name,
                deal_type=exit_type,
                direction=exit_direction,
                volume=f"{volume:.2f}",
                price=_fmt_price(close_price, sym_name),
                order_id=order_id,
                commission=f"{commission / 2:.2f}",
                fee="0.00",
                swap=f"{swap:.2f}",
                profit=f"{net_profit:.2f}",
                balance=f"{running_balance:.2f}",
                comment="",
            )
        )
        deal_id += 1
        order_id += 1

    # -------------------------------------------------------------------
    # Compute expected metrics
    # -------------------------------------------------------------------
    profits = np.array(trade_profits)
    total_pnl = float(np.sum(profits))
    trade_count = int(len(profits))
    wins = profits[profits > 0]
    losses = profits[profits < 0]
    win_rate = float(len(wins) / trade_count) if trade_count > 0 else 0.0
    avg_win = float(np.mean(wins)) if len(wins) > 0 else 0.0
    avg_loss = float(np.mean(losses)) if len(losses) > 0 else 0.0

    # Max drawdown from running equity
    equities = np.array([s[1] for s in equity_snapshots])
    running_max = np.maximum.accumulate(equities)
    drawdowns = running_max - equities
    max_drawdown = float(np.max(drawdowns))

    # Sharpe ratio: annualized from daily returns
    # Group equity snapshots by date
    daily_equity: dict[str, float] = {}
    for dt, eq in equity_snapshots:
        day_key = dt.strftime("%Y-%m-%d")
        daily_equity[day_key] = eq  # last equity of the day

    sorted_days = sorted(daily_equity.keys())
    if len(sorted_days) >= 2:
        daily_vals = np.array([daily_equity[d] for d in sorted_days])
        daily_returns = np.diff(daily_vals) / daily_vals[:-1]
        mean_ret = float(np.mean(daily_returns))
        std_ret = float(np.std(daily_returns, ddof=1))
        sharpe = (mean_ret / std_ret) * math.sqrt(252) if std_ret > 0 else 0.0
    else:
        sharpe = 0.0

    expected_metrics = {
        "total_pnl": round(total_pnl, 2),
        "trade_count": trade_count,
        "win_rate": round(win_rate, 4),
        "max_drawdown": round(max_drawdown, 2),
        "sharpe": round(sharpe, 4),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
    }

    # -------------------------------------------------------------------
    # Assemble HTML
    # -------------------------------------------------------------------
    html_parts: list[str] = [_HTML_HEAD, _TABLE_HEADER]
    html_parts.extend(rows)
    html_parts.append(_HTML_TAIL)
    html_string = "".join(html_parts)

    return html_string, expected_metrics
