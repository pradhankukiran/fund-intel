"use client";

import { useState } from "react";
import { ChevronDown, ChevronRight, FileSearch } from "lucide-react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getTrades } from "@/lib/api";
import type { Trade } from "@/lib/types";

interface AuditTrailProps {
  tradeIds: number[];
  label?: string;
}

export function AuditTrail({ tradeIds, label }: AuditTrailProps) {
  const [open, setOpen] = useState(false);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleOpen = async () => {
    if (!open && !loaded) {
      try {
        setError(null);
        // NOTE: getTrades() fetches all trades then filters client-side.
        // Ideally, the backend would support a batch-get-by-ids endpoint
        // to avoid over-fetching.
        const all = await getTrades();
        setTrades(all.filter((t) => tradeIds.includes(t.id)));
        setLoaded(true);
      } catch (err) {
        setError("Failed to load trade details");
        console.error(err);
      }
    }
    setOpen(!open);
  };

  if (tradeIds.length === 0) return null;

  return (
    <div className="rounded-lg border border-slate-800">
      <button
        onClick={handleOpen}
        className="flex w-full items-center gap-2 p-2 text-left text-xs hover:bg-slate-800/50"
      >
        <FileSearch className="h-3.5 w-3.5 text-slate-500" />
        {open ? (
          <ChevronDown className="h-3 w-3 text-slate-500" />
        ) : (
          <ChevronRight className="h-3 w-3 text-slate-500" />
        )}
        <span className="text-slate-400">
          {label ?? "Audit trail"}: {tradeIds.length} trades
        </span>
      </button>
      {open && error && (
        <div className="p-2 text-xs text-red-400">{error}</div>
      )}
      {open && trades.length > 0 && (
        <div className="max-h-60 overflow-auto border-t border-slate-800">
          <Table>
            <TableHeader>
              <TableRow className="text-xs">
                <TableHead>Ticket</TableHead>
                <TableHead>Symbol</TableHead>
                <TableHead>Dir</TableHead>
                <TableHead>Vol</TableHead>
                <TableHead>Open</TableHead>
                <TableHead>Close</TableHead>
                <TableHead className="text-right">Profit</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {trades.slice(0, 50).map((t) => (
                <TableRow key={t.id} className="text-xs">
                  <TableCell className="font-mono">{t.ticket}</TableCell>
                  <TableCell>{t.symbol}</TableCell>
                  <TableCell>
                    <span
                      className={
                        t.direction === "long" ? "text-emerald-400" : "text-red-400"
                      }
                    >
                      {t.direction}
                    </span>
                  </TableCell>
                  <TableCell>{t.volume}</TableCell>
                  <TableCell>{t.open_time.slice(0, 16)}</TableCell>
                  <TableCell>{t.close_time.slice(0, 16)}</TableCell>
                  <TableCell
                    className={`text-right font-mono ${
                      t.profit >= 0 ? "text-emerald-400" : "text-red-400"
                    }`}
                  >
                    ${t.profit.toFixed(2)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          {trades.length > 50 && (
            <div className="p-2 text-center text-xs text-slate-500">
              Showing 50 of {trades.length} trades
            </div>
          )}
        </div>
      )}
    </div>
  );
}
