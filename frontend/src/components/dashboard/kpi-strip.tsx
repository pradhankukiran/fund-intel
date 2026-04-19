"use client";

import type { MetricsSummary } from "@/lib/types";
import { formatCurrency, formatPercent, formatRatio, pnlColor } from "@/lib/format";
import { cn } from "@/lib/utils";

interface KpiItem {
  label: string;
  value: string;
  colorClass?: string;
}

function buildKpis(data: MetricsSummary): KpiItem[] {
  return [
    {
      label: "Total PnL",
      value: formatCurrency(data.total_pnl),
      colorClass: pnlColor(data.total_pnl),
    },
    { label: "Trades", value: data.total_trades.toLocaleString() },
    {
      label: "Win Rate",
      value: formatPercent(data.win_rate),
      colorClass: data.win_rate >= 0.5 ? "text-profit" : "text-loss",
    },
    {
      label: "Profit Factor",
      value: formatRatio(data.profit_factor),
      colorClass:
        data.profit_factor === null
          ? undefined
          : data.profit_factor >= 1
            ? "text-profit"
            : "text-loss",
    },
    {
      label: "Sharpe",
      value: formatRatio(data.sharpe_ratio),
      colorClass: data.sharpe_ratio >= 1 ? "text-profit" : undefined,
    },
    {
      label: "Sortino",
      value: formatRatio(data.sortino_ratio),
      colorClass: data.sortino_ratio >= 1 ? "text-profit" : undefined,
    },
    {
      label: "Max DD",
      value: formatPercent(data.max_drawdown_pct),
      colorClass: "text-loss",
    },
    {
      label: "Calmar",
      value: formatRatio(data.calmar_ratio),
      colorClass: data.calmar_ratio >= 1 ? "text-profit" : undefined,
    },
    {
      label: "Expectancy",
      value: formatCurrency(data.expectancy),
      colorClass: pnlColor(data.expectancy),
    },
  ];
}

export function KpiStrip({ data }: { data: MetricsSummary }) {
  const kpis = buildKpis(data);

  return (
    <div className="flex items-stretch overflow-x-auto rounded-lg border border-border bg-card">
      {kpis.map((kpi, i) => (
        <div
          key={kpi.label}
          className={cn(
            "flex min-w-0 flex-1 flex-col items-center justify-center px-3 py-3",
            i > 0 && "border-l border-border"
          )}
        >
          <span className="text-[9px] font-medium uppercase tracking-wider text-muted-foreground">
            {kpi.label}
          </span>
          <span
            className={cn(
              "mt-0.5 text-base font-semibold",
              kpi.colorClass ?? "text-foreground"
            )}
            data-numeric
          >
            {kpi.value}
          </span>
        </div>
      ))}
    </div>
  );
}
