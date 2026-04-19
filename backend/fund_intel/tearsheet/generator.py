"""Tear sheet generator: HTML preview + WeasyPrint PDF."""

from datetime import datetime
from pathlib import Path

import pandas as pd
from jinja2 import BaseLoader, Environment

from ..metrics.engine import MetricsEngine
from .charts import (
    drawdown_chart,
    equity_curve_chart,
    exposure_pie_chart,
    pnl_bar_chart,
)

_TEMPLATE_PATH = Path(__file__).parent / "template.html"


def generate_tearsheet_html(
    engine: MetricsEngine,
    filename: str = "Statement",
) -> str:
    """Generate tear sheet HTML from a MetricsEngine instance."""
    summary = engine.summary()
    curve = engine.equity_curve()
    pnl_items = engine.pnl_attribution("symbol")
    exposure_items = engine.exposure()

    # Charts
    dates = [p["date"] for p in curve] if curve else []
    equities = [p["equity"] for p in curve] if curve else []
    drawdowns = [p.get("drawdown_pct", 0) for p in curve] if curve else []

    eq_chart = equity_curve_chart(dates, equities) if dates else ""
    dd_chart = drawdown_chart(dates, drawdowns) if dates else ""

    pnl_groups = [p["group"] for p in pnl_items[:8]]
    pnl_values = [p["pnl"] for p in pnl_items[:8]]
    pnl_ch = pnl_bar_chart(pnl_groups, pnl_values) if pnl_groups else ""

    exp_groups = [e["group"] for e in exposure_items[:6]]
    exp_weights = [e.get("abs_pnl", e.get("weight", 0)) for e in exposure_items[:6]]
    if sum(exp_weights) > 0:
        total = sum(exp_weights)
        exp_weights = [w / total * 100 for w in exp_weights]
    exp_ch = exposure_pie_chart(exp_groups, exp_weights) if exp_groups else ""

    # Date range
    date_range = ""
    if dates:
        date_range = f"{dates[0]} to {dates[-1]}"

    env = Environment(loader=BaseLoader(), autoescape=True)
    template = env.from_string(_TEMPLATE_PATH.read_text())
    return template.render(
        filename=filename,
        date_range=date_range,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        total_pnl=summary["total_pnl"],
        total_trades=summary["total_trades"],
        win_rate=summary["win_rate"],
        avg_win=summary["avg_win"],
        avg_loss=summary["avg_loss"],
        profit_factor=None if summary["profit_factor"] in (float("inf"), float("-inf")) else summary["profit_factor"],
        expectancy=summary["expectancy"],
        sharpe=summary["sharpe"],
        sortino=summary["sortino"],
        max_drawdown=summary["max_drawdown"],
        ann_vol=summary["annualized_vol"],
        calmar=summary["calmar_ratio"],
        equity_chart=eq_chart,
        drawdown_chart=dd_chart,
        pnl_chart=pnl_ch,
        exposure_chart=exp_ch,
    )


def generate_tearsheet_pdf(
    engine: MetricsEngine,
    filename: str = "Statement",
) -> bytes:
    """Generate tear sheet PDF bytes."""
    from weasyprint import HTML

    html_str = generate_tearsheet_html(engine, filename)
    return HTML(string=html_str).write_pdf()
