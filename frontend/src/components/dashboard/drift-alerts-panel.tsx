"use client";

import { useState } from "react";
import { CheckCircle, ChevronDown, ChevronRight } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { DriftAlert } from "@/lib/types";

const severityOrder = { high: 0, medium: 1, low: 2 } as const;

const severityDot: Record<string, string> = {
  high: "bg-severity-high",
  medium: "bg-severity-medium",
  low: "bg-severity-low",
};

const severityBadge: Record<string, string> = {
  high: "border-severity-high/30 bg-severity-high/10 text-severity-high",
  medium: "border-severity-medium/30 bg-severity-medium/10 text-severity-medium",
  low: "border-severity-low/30 bg-severity-low/10 text-severity-low",
};

export function DriftAlertsPanel({ data }: { data: DriftAlert[] }) {
  const sorted = [...data].sort(
    (a, b) => severityOrder[a.severity] - severityOrder[b.severity]
  );

  return (
    <Card className="border-border bg-card">
      <CardHeader className="pb-2">
        <CardTitle className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
          Drift Alerts
        </CardTitle>
      </CardHeader>
      <CardContent>
        {sorted.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-8 text-center">
            <CheckCircle className="mb-2 h-8 w-8 text-profit" />
            <p className="text-sm text-muted-foreground">No drift detected</p>
          </div>
        ) : (
          <div className="space-y-1">
            {sorted.map((alert, i) => (
              <AlertRow key={i} alert={alert} />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function AlertRow({ alert }: { alert: DriftAlert }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="rounded-md border border-border/50">
      <button
        onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-2 px-3 py-2 text-left text-[12px] transition-colors hover:bg-secondary/30"
      >
        <span
          className={cn("h-2 w-2 shrink-0 rounded-none", severityDot[alert.severity])}
        />
        <Badge
          variant="outline"
          className={cn("text-[10px] px-1.5 py-0", severityBadge[alert.severity])}
        >
          {alert.severity}
        </Badge>
        <span className="flex-1 truncate text-foreground">{alert.metric}</span>
        <span className="font-mono text-muted-foreground" data-numeric>
          {alert.change_pct > 0 ? "+" : ""}
          {alert.change_pct.toFixed(1)}%
        </span>
        {open ? (
          <ChevronDown className="h-3 w-3 text-muted-foreground" />
        ) : (
          <ChevronRight className="h-3 w-3 text-muted-foreground" />
        )}
      </button>
      {open && (
        <div className="border-t border-border/50 px-3 py-2 text-[11px] text-muted-foreground">
          <p>{alert.description}</p>
          <div className="mt-1 flex gap-4 font-mono" data-numeric>
            <span>Current: {alert.current_value.toFixed(4)}</span>
            <span>Baseline: {alert.baseline_value.toFixed(4)}</span>
          </div>
        </div>
      )}
    </div>
  );
}
