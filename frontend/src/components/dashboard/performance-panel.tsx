"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartTooltip } from "@/components/charts/chart-tooltip";
import {
  CHART_COLORS,
  GRID_STROKE,
  AXIS_TICK,
  AREA_GRADIENT_TEAL,
  AREA_GRADIENT_LOSS,
} from "@/components/charts/chart-config";
import { formatCompactCurrency } from "@/lib/format";
import type { EquityCurvePoint } from "@/lib/types";

export function PerformancePanel({ data }: { data: EquityCurvePoint[] }) {
  if (!data || data.length === 0) {
    return (
      <Card className="border-border bg-card">
        <CardContent className="flex h-[400px] items-center justify-center text-sm text-muted-foreground">
          No equity data available
        </CardContent>
      </Card>
    );
  }

  const drawdownData = data.map((d) => ({
    date: d.date,
    drawdown: d.drawdown_pct * 100,
  }));

  return (
    <Card className="border-border bg-card">
      <CardHeader className="pb-2">
        <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
          Performance
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-1 px-2">
        {/* Equity Curve */}
        <ResponsiveContainer width="100%" height={260}>
          <AreaChart data={data} margin={{ top: 4, right: 12, bottom: 0, left: 4 }}>
            <defs>
              <linearGradient id="eqGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={AREA_GRADIENT_TEAL.start.color} stopOpacity={AREA_GRADIENT_TEAL.start.opacity} />
                <stop offset="95%" stopColor={AREA_GRADIENT_TEAL.end.color} stopOpacity={AREA_GRADIENT_TEAL.end.opacity} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke={GRID_STROKE} />
            <XAxis
              dataKey="date"
              tick={AXIS_TICK}
              tickFormatter={(v: string) => v.slice(5)}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tick={AXIS_TICK}
              tickFormatter={(v: number) => formatCompactCurrency(v)}
              axisLine={false}
              tickLine={false}
              width={52}
            />
            <Tooltip
              content={
                <ChartTooltip
                  valueFormatter={(v) => `$${v.toFixed(2)}`}
                />
              }
            />
            <Area
              type="monotone"
              dataKey="equity"
              name="Equity"
              stroke={CHART_COLORS.teal}
              strokeWidth={1.5}
              fill="url(#eqGrad)"
            />
          </AreaChart>
        </ResponsiveContainer>

        {/* Drawdown */}
        <ResponsiveContainer width="100%" height={120}>
          <AreaChart data={drawdownData} margin={{ top: 0, right: 12, bottom: 0, left: 4 }}>
            <defs>
              <linearGradient id="ddGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor={AREA_GRADIENT_LOSS.start.color} stopOpacity={AREA_GRADIENT_LOSS.start.opacity} />
                <stop offset="95%" stopColor={AREA_GRADIENT_LOSS.end.color} stopOpacity={AREA_GRADIENT_LOSS.end.opacity} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke={GRID_STROKE} />
            <XAxis
              dataKey="date"
              tick={AXIS_TICK}
              tickFormatter={(v: string) => v.slice(5)}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tick={AXIS_TICK}
              tickFormatter={(v: number) => `${v.toFixed(1)}%`}
              axisLine={false}
              tickLine={false}
              width={52}
            />
            <Tooltip
              content={
                <ChartTooltip
                  valueFormatter={(v) => `${v.toFixed(2)}%`}
                />
              }
            />
            <Area
              type="monotone"
              dataKey="drawdown"
              name="Drawdown"
              stroke={CHART_COLORS.coral}
              strokeWidth={1}
              fill="url(#ddGrad)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
