"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { MetricsSummary } from "@/lib/types";
import { formatPercent, formatRatio } from "@/lib/format";
import { cn } from "@/lib/utils";

interface RiskMetric {
  label: string;
  value: string;
  color: "green" | "amber" | "red" | "neutral";
}

function getRiskMetrics(data: MetricsSummary): RiskMetric[] {
  return [
    {
      label: "Sharpe Ratio",
      value: formatRatio(data.sharpe_ratio),
      color: data.sharpe_ratio >= 1 ? "green" : data.sharpe_ratio >= 0.5 ? "amber" : "red",
    },
    {
      label: "Sortino Ratio",
      value: formatRatio(data.sortino_ratio),
      color: data.sortino_ratio >= 1.5 ? "green" : data.sortino_ratio >= 0.5 ? "amber" : "red",
    },
    {
      label: "Max Drawdown",
      value: formatPercent(data.max_drawdown_pct),
      color: Math.abs(data.max_drawdown_pct) < 0.1 ? "green" : Math.abs(data.max_drawdown_pct) < 0.2 ? "amber" : "red",
    },
    {
      label: "Calmar Ratio",
      value: formatRatio(data.calmar_ratio),
      color: data.calmar_ratio >= 1 ? "green" : data.calmar_ratio >= 0.5 ? "amber" : "red",
    },
    {
      label: "Volatility",
      value: formatPercent(data.annualized_volatility),
      color: data.annualized_volatility < 0.15 ? "green" : data.annualized_volatility < 0.25 ? "amber" : "red",
    },
    {
      label: "Expectancy",
      value: `$${data.expectancy.toFixed(2)}`,
      color: data.expectancy > 0 ? "green" : "red",
    },
  ];
}

const indicatorColors = {
  green: "bg-profit",
  amber: "bg-severity-medium",
  red: "bg-loss",
  neutral: "bg-muted-foreground",
};

export function RiskPanel({ data }: { data: MetricsSummary }) {
  const metrics = getRiskMetrics(data);

  return (
    <Card className="border-border bg-card">
      <CardHeader className="pb-2">
        <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
          Risk Profile
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 gap-3">
          {metrics.map((m) => (
            <div
              key={m.label}
              className="rounded-md border border-border bg-secondary/30 px-3 py-2.5"
            >
              <div className="flex items-center gap-1.5">
                <span
                  className={cn(
                    "h-1.5 w-1.5 rounded-full",
                    indicatorColors[m.color]
                  )}
                />
                <span className="text-[9px] font-medium uppercase tracking-wider text-muted-foreground">
                  {m.label}
                </span>
              </div>
              <div className="mt-1 font-mono text-base font-semibold text-foreground" data-numeric>
                {m.value}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
