"""Static chart rendering with Matplotlib for tear sheet PDF."""

import base64
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd


def _fig_to_base64(fig: plt.Figure) -> str:
    try:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="#0f172a")
        buf.seek(0)
        return base64.b64encode(buf.read()).decode("utf-8")
    finally:
        plt.close(fig)


def equity_curve_chart(dates: list[str], equities: list[float]) -> str:
    fig, ax = plt.subplots(figsize=(8, 2.5))
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")

    x = pd.to_datetime(dates)
    ax.fill_between(x, equities, alpha=0.2, color="#3b82f6")
    ax.plot(x, equities, color="#3b82f6", linewidth=1.5)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.tick_params(colors="#94a3b8", labelsize=7)
    ax.spines[:].set_color("#1e293b")
    ax.set_ylabel("Equity ($)", color="#94a3b8", fontsize=8)
    ax.grid(True, alpha=0.15, color="#334155")

    return _fig_to_base64(fig)


def drawdown_chart(dates: list[str], drawdowns: list[float]) -> str:
    fig, ax = plt.subplots(figsize=(8, 1.8))
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")

    x = pd.to_datetime(dates)
    dd_pct = [d * 100 for d in drawdowns]
    ax.fill_between(x, dd_pct, alpha=0.3, color="#ef4444")
    ax.plot(x, dd_pct, color="#ef4444", linewidth=1)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.tick_params(colors="#94a3b8", labelsize=7)
    ax.spines[:].set_color("#1e293b")
    ax.set_ylabel("DD (%)", color="#94a3b8", fontsize=8)
    ax.grid(True, alpha=0.15, color="#334155")

    return _fig_to_base64(fig)


def pnl_bar_chart(groups: list[str], pnls: list[float]) -> str:
    fig, ax = plt.subplots(figsize=(4, 2.5))
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")

    colors = ["#22c55e" if p >= 0 else "#ef4444" for p in pnls]
    ax.barh(groups, pnls, color=colors, height=0.6)
    ax.tick_params(colors="#94a3b8", labelsize=7)
    ax.spines[:].set_color("#1e293b")
    ax.set_xlabel("PnL ($)", color="#94a3b8", fontsize=8)
    ax.grid(True, alpha=0.15, color="#334155", axis="x")

    return _fig_to_base64(fig)


def exposure_pie_chart(groups: list[str], weights: list[float]) -> str:
    fig, ax = plt.subplots(figsize=(3.5, 3))
    fig.patch.set_facecolor("#0f172a")

    colors = ["#3b82f6", "#8b5cf6", "#ec4899", "#f59e0b", "#22c55e", "#06b6d4"]
    wedges, texts, autotexts = ax.pie(
        weights,
        labels=groups,
        autopct="%1.0f%%",
        colors=colors[: len(groups)],
        textprops={"color": "#94a3b8", "fontsize": 7},
        pctdistance=0.8,
        wedgeprops={"linewidth": 0.5, "edgecolor": "#0f172a"},
    )
    for t in autotexts:
        t.set_color("#e2e8f0")
        t.set_fontsize(6)

    return _fig_to_base64(fig)
