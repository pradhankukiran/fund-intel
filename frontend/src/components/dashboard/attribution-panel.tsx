"use client";

import { useEffect, useRef, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ChartTooltip } from "@/components/charts/chart-tooltip";
import { GRID_STROKE, AXIS_TICK, PROFIT_COLOR, LOSS_COLOR } from "@/components/charts/chart-config";
import { formatCurrency, formatPercent } from "@/lib/format";
import { getPnlAttribution } from "@/lib/api";
import type { PnlAttributionItem } from "@/lib/types";
import { cn } from "@/lib/utils";

const TABS = [
  { key: "symbol", label: "Symbol" },
  { key: "asset_class", label: "Asset Class" },
  { key: "strategy", label: "Strategy" },
] as const;

type TabKey = (typeof TABS)[number]["key"];

export function AttributionPanel({ sourceId }: { sourceId: number }) {
  const [activeTab, setActiveTab] = useState<TabKey>("symbol");
  const [data, setData] = useState<PnlAttributionItem[]>([]);
  const [loading, setLoading] = useState(false);
  const cache = useRef<Partial<Record<TabKey, PnlAttributionItem[]>>>({});

  useEffect(() => {
    cache.current = {};
  }, [sourceId]);

  useEffect(() => {
    if (cache.current[activeTab]) {
      setData(cache.current[activeTab]!);
      return;
    }
    let cancelled = false;
    setLoading(true);
    getPnlAttribution(sourceId, activeTab)
      .then((res) => {
        if (!cancelled) {
          cache.current[activeTab] = res;
          setData(res);
        }
      })
      .catch((err) => {
        if (!cancelled) console.error("Attribution fetch error:", err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [sourceId, activeTab]);

  return (
    <Card className="border-border bg-card">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
          Attribution
        </CardTitle>
        <div className="flex gap-0.5 rounded-md bg-secondary/50 p-0.5">
          {TABS.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={cn(
                "rounded-sm px-2.5 py-1 text-[11px] font-medium transition-colors",
                activeTab === tab.key
                  ? "bg-background text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="flex h-[320px] items-center justify-center text-sm text-muted-foreground">
            Loading...
          </div>
        ) : data.length === 0 ? (
          <div className="flex h-[320px] items-center justify-center text-sm text-muted-foreground">
            No attribution data
          </div>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={data} margin={{ top: 4, right: 12, bottom: 0, left: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={GRID_STROKE} />
                <XAxis dataKey="group" tick={AXIS_TICK} axisLine={false} tickLine={false} />
                <YAxis
                  tick={AXIS_TICK}
                  tickFormatter={(v: number) => `$${v.toFixed(0)}`}
                  axisLine={false}
                  tickLine={false}
                  width={52}
                />
                <Tooltip
                  content={
                    <ChartTooltip valueFormatter={(v) => formatCurrency(v)} />
                  }
                />
                <Bar dataKey="pnl" name="PnL" radius={[3, 3, 0, 0]}>
                  {data.map((entry, i) => (
                    <Cell
                      key={i}
                      fill={entry.pnl >= 0 ? PROFIT_COLOR : LOSS_COLOR}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>

            {/* Compact table */}
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-[11px]">
                <thead>
                  <tr className="border-b border-border text-muted-foreground">
                    <th className="pb-1.5 text-left font-medium">Group</th>
                    <th className="pb-1.5 text-right font-medium">PnL</th>
                    <th className="pb-1.5 text-right font-medium">Trades</th>
                    <th className="pb-1.5 text-right font-medium">Win Rate</th>
                  </tr>
                </thead>
                <tbody>
                  {data.map((row) => (
                    <tr key={row.group} className="border-b border-border/50">
                      <td className="py-1.5 font-medium text-foreground">
                        {row.group}
                      </td>
                      <td
                        className={cn(
                          "py-1.5 text-right font-mono",
                          row.pnl >= 0 ? "text-profit" : "text-loss"
                        )}
                        data-numeric
                      >
                        {formatCurrency(row.pnl)}
                      </td>
                      <td className="py-1.5 text-right text-muted-foreground" data-numeric>
                        {row.trade_count}
                      </td>
                      <td className="py-1.5 text-right text-muted-foreground" data-numeric>
                        {formatPercent(row.win_rate)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
