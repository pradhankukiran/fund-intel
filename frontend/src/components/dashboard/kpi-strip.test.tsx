import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { MetricsSummary } from "@/lib/types";

import { KpiStrip } from "./kpi-strip";

const base: MetricsSummary = {
  total_trades: 120,
  total_pnl: 4500,
  win_rate: 0.62,
  avg_win: 120.5,
  avg_loss: -40.5,
  profit_factor: 2.5,
  sharpe_ratio: 1.3,
  sortino_ratio: 1.8,
  max_drawdown_pct: -0.18,
  max_drawdown_peak_date: "2026-03-01",
  max_drawdown_trough_date: "2026-03-15",
  annualized_volatility: 0.22,
  calmar_ratio: 1.1,
  expectancy: 35.2,
};

describe("KpiStrip", () => {
  it("renders a formatted profit factor", () => {
    render(<KpiStrip data={base} />);
    expect(screen.getByText("2.50")).toBeInTheDocument();
  });

  it("renders '—' when profit_factor is null (no losses case)", () => {
    render(<KpiStrip data={{ ...base, profit_factor: null }} />);
    // Every undefined ratio renders as em dash; scope the query to the Profit Factor tile.
    const label = screen.getByText("Profit Factor");
    const tile = label.closest("div")!;
    expect(tile).toHaveTextContent("—");
  });
});
