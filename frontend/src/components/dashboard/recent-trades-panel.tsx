"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";
import { formatCurrency, pnlColor } from "@/lib/format";
import type { Trade } from "@/lib/types";

export function RecentTradesPanel({ data }: { data: Trade[] }) {
  const recent = data.slice(0, 20);

  return (
    <Card className="border-border bg-card">
      <CardHeader className="pb-2">
        <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
          Recent Trades
        </CardTitle>
      </CardHeader>
      <CardContent className="px-0 pb-0">
        {recent.length === 0 ? (
          <div className="flex h-40 items-center justify-center text-sm text-muted-foreground">
            No trades
          </div>
        ) : (
          <ScrollArea className="h-[280px]">
            <table className="w-full text-[11px]">
              <thead>
                <tr className="sticky top-0 border-b border-border bg-card text-muted-foreground">
                  <th className="px-4 pb-1.5 text-left font-medium">Symbol</th>
                  <th className="px-2 pb-1.5 text-left font-medium">Dir</th>
                  <th className="px-2 pb-1.5 text-right font-medium">Vol</th>
                  <th className="px-2 pb-1.5 text-right font-medium">Profit</th>
                  <th className="px-4 pb-1.5 text-right font-medium">Closed</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((trade) => (
                  <tr
                    key={trade.id}
                    className="h-7 border-b border-border/30 transition-colors hover:bg-secondary/20"
                  >
                    <td className="px-4 font-medium text-foreground">
                      {trade.symbol}
                    </td>
                    <td className="px-2">
                      <span className="flex items-center gap-1">
                        <span
                          className={cn(
                            "h-1.5 w-1.5 rounded-none",
                            trade.direction === "long" ? "bg-profit" : "bg-loss"
                          )}
                        />
                        <span className="text-muted-foreground">
                          {trade.direction}
                        </span>
                      </span>
                    </td>
                    <td className="px-2 text-right font-mono text-muted-foreground" data-numeric>
                      {trade.volume}
                    </td>
                    <td
                      className={cn(
                        "px-2 text-right font-mono",
                        pnlColor(trade.profit)
                      )}
                      data-numeric
                    >
                      {formatCurrency(trade.profit)}
                    </td>
                    <td className="px-4 text-right text-muted-foreground">
                      {trade.close_time.slice(5, 16)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  );
}
