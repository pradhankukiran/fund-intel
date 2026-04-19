"use client";

import { useMemo, useState } from "react";
import { Tag } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { formatCurrency, pnlColor } from "@/lib/format";
import type { Trade } from "@/lib/types";

import { TagStrategyDialog } from "./tag-strategy-dialog";

interface RecentTradesPanelProps {
  data: Trade[];
  onTagged?: (updated: number, strategy: string) => void;
}

export function RecentTradesPanel({ data, onTagged }: RecentTradesPanelProps) {
  const recent = useMemo(() => data.slice(0, 20), [data]);

  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());
  const [dialogOpen, setDialogOpen] = useState(false);
  const [flash, setFlash] = useState<string | null>(null);

  const allSelected = recent.length > 0 && selectedIds.size === recent.length;

  function toggle(id: number) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }

  function toggleAll() {
    setSelectedIds(allSelected ? new Set() : new Set(recent.map((t) => t.id)));
  }

  function handleTagged(updated: number, strategy: string) {
    setFlash(`Tagged ${updated} trade${updated === 1 ? "" : "s"} as "${strategy}"`);
    setSelectedIds(new Set());
    onTagged?.(updated, strategy);
    setTimeout(() => setFlash(null), 3000);
  }

  return (
    <>
      <Card className="border-border bg-card">
        <CardHeader className="flex-row items-center justify-between gap-4 pb-2">
          <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
            Recent Trades
          </CardTitle>
          <div className="flex items-center gap-2">
            {flash && (
              <span role="status" className="text-[11px] text-profit">
                {flash}
              </span>
            )}
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setDialogOpen(true)}
              disabled={selectedIds.size === 0}
              aria-label={`Tag ${selectedIds.size} selected trades with a strategy`}
              className="h-7 gap-1 text-xs"
            >
              <Tag className="h-3 w-3" aria-hidden />
              Tag strategy
              {selectedIds.size > 0 && (
                <span className="ml-1 text-muted-foreground">
                  ({selectedIds.size})
                </span>
              )}
            </Button>
          </div>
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
                    <th className="w-8 px-3 pb-1.5">
                      <input
                        type="checkbox"
                        aria-label="Select all trades"
                        checked={allSelected}
                        onChange={toggleAll}
                        className="h-3 w-3 cursor-pointer"
                      />
                    </th>
                    <th className="px-4 pb-1.5 text-left font-medium">Symbol</th>
                    <th className="px-2 pb-1.5 text-left font-medium">Dir</th>
                    <th className="px-2 pb-1.5 text-left font-medium">Strategy</th>
                    <th className="px-2 pb-1.5 text-right font-medium">Vol</th>
                    <th className="px-2 pb-1.5 text-right font-medium">Profit</th>
                    <th className="px-4 pb-1.5 text-right font-medium">Closed</th>
                  </tr>
                </thead>
                <tbody>
                  {recent.map((trade) => {
                    const checked = selectedIds.has(trade.id);
                    return (
                      <tr
                        key={trade.id}
                        data-selected={checked || undefined}
                        className="h-7 border-b border-border/30 transition-colors data-[selected]:bg-primary/5 hover:bg-secondary/20"
                      >
                        <td className="px-3">
                          <input
                            type="checkbox"
                            aria-label={`Select trade ${trade.ticket}`}
                            checked={checked}
                            onChange={() => toggle(trade.id)}
                            className="h-3 w-3 cursor-pointer"
                          />
                        </td>
                        <td className="px-4 font-medium text-foreground">
                          {trade.symbol}
                        </td>
                        <td className="px-2">
                          <span className="flex items-center gap-1">
                            <span
                              className={cn(
                                "h-1.5 w-1.5 rounded-none",
                                trade.direction === "long" ? "bg-profit" : "bg-loss",
                              )}
                            />
                            <span className="text-muted-foreground">
                              {trade.direction}
                            </span>
                          </span>
                        </td>
                        <td className="px-2 text-muted-foreground">
                          {trade.strategy_tag ?? "—"}
                        </td>
                        <td
                          className="px-2 text-right font-mono text-muted-foreground"
                          data-numeric
                        >
                          {trade.volume}
                        </td>
                        <td
                          className={cn(
                            "px-2 text-right font-mono",
                            pnlColor(trade.profit),
                          )}
                          data-numeric
                        >
                          {formatCurrency(trade.profit)}
                        </td>
                        <td className="px-4 text-right text-muted-foreground">
                          {trade.close_time.slice(5, 16)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </ScrollArea>
          )}
        </CardContent>
      </Card>

      <TagStrategyDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        tradeIds={Array.from(selectedIds)}
        onTagged={handleTagged}
      />
    </>
  );
}
