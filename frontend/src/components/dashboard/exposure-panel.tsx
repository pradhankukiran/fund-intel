"use client";

import { Cell, Pie, PieChart, ResponsiveContainer } from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CHART_PALETTE } from "@/components/charts/chart-config";
import { formatCurrency, formatPercent, pnlColor } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { ExposureItem } from "@/lib/types";

export function ExposurePanel({ data }: { data: ExposureItem[] }) {
  if (!data || data.length === 0) {
    return (
      <Card className="border-border bg-card">
        <CardContent className="flex h-[320px] items-center justify-center text-sm text-muted-foreground">
          No exposure data
        </CardContent>
      </Card>
    );
  }

  const chartData = data.map((d) => ({
    name: d.group,
    value: d.weight * 100,
    pnl: d.pnl,
    trades: d.trade_count,
  }));

  return (
    <Card className="border-border bg-card">
      <CardHeader className="pb-2">
        <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
          Exposure
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex items-center gap-4">
          {/* Donut */}
          <div className="shrink-0">
            <ResponsiveContainer width={160} height={160}>
              <PieChart>
                <Pie
                  data={chartData}
                  cx="50%"
                  cy="50%"
                  innerRadius={42}
                  outerRadius={72}
                  paddingAngle={2}
                  dataKey="value"
                  nameKey="name"
                  stroke="none"
                >
                  {chartData.map((_, i) => (
                    <Cell key={i} fill={CHART_PALETTE[i % CHART_PALETTE.length]} />
                  ))}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Legend */}
          <div className="flex-1 space-y-1.5">
            {data.map((item, i) => (
              <div key={item.group} className="flex items-center gap-2 text-[11px]">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-sm"
                  style={{ background: CHART_PALETTE[i % CHART_PALETTE.length] }}
                />
                <span className="min-w-0 flex-1 truncate text-foreground">
                  {item.group}
                </span>
                <span className="font-mono text-muted-foreground" data-numeric>
                  {formatPercent(item.weight)}
                </span>
                <span
                  className={cn("font-mono", pnlColor(item.pnl))}
                  data-numeric
                >
                  {formatCurrency(item.pnl)}
                </span>
                <span className="text-muted-foreground" data-numeric>
                  {item.trade_count}t
                </span>
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
