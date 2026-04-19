"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Upload } from "lucide-react";
import { useSource } from "@/components/source-context";
import { KpiStrip } from "@/components/dashboard/kpi-strip";
import { PerformancePanel } from "@/components/dashboard/performance-panel";
import { RiskPanel } from "@/components/dashboard/risk-panel";
import { AttributionPanel } from "@/components/dashboard/attribution-panel";
import { ExposurePanel } from "@/components/dashboard/exposure-panel";
import { DriftAlertsPanel } from "@/components/dashboard/drift-alerts-panel";
import { RecentTradesPanel } from "@/components/dashboard/recent-trades-panel";
import { LoadingSkeleton } from "@/components/loading-skeleton";
import { EmptyState } from "@/components/empty-state";
import { Button } from "@/components/ui/button";
import {
  getMetricsSummary,
  getEquityCurve,
  getExposure,
  getDrift,
  getTrades,
} from "@/lib/api";
import type {
  MetricsSummary,
  EquityCurvePoint,
  ExposureItem,
  DriftAlert,
  Trade,
} from "@/lib/types";

export default function DashboardPage() {
  const {
    sources,
    activeSourceId,
    isLoading: sourcesLoading,
    error: sourcesError,
    refresh: refreshSources,
  } = useSource();
  const [summary, setSummary] = useState<MetricsSummary | null>(null);
  const [equityCurve, setEquityCurve] = useState<EquityCurvePoint[]>([]);
  const [exposure, setExposure] = useState<ExposureItem[]>([]);
  const [drift, setDrift] = useState<DriftAlert[]>([]);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);

  const retry = useCallback(() => setReloadToken((n) => n + 1), []);

  useEffect(() => {
    if (activeSourceId === null) return;

    const controller = new AbortController();
    // Initial loading state setup for a fetch-triggering effect.
    /* eslint-disable react-hooks/set-state-in-effect */
    setLoading(true);
    setError(null);
    /* eslint-enable react-hooks/set-state-in-effect */

    Promise.all([
      getMetricsSummary(activeSourceId),
      getEquityCurve(activeSourceId),
      getExposure(activeSourceId),
      getDrift(activeSourceId),
      getTrades({ source_id: activeSourceId }),
    ])
      .then(([s, ec, e, d, t]) => {
        if (!controller.signal.aborted) {
          setSummary(s);
          setEquityCurve(ec);
          setExposure(e);
          setDrift(d);
          setTrades(t);
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          const message = err instanceof Error ? err.message : String(err);
          setError(message);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [activeSourceId, reloadToken]);

  if (sourcesLoading) return <LoadingSkeleton />;

  if (sourcesError) {
    return (
      <div
        role="alert"
        className="border border-destructive/40 bg-destructive/5 p-6 text-sm"
      >
        <div className="flex items-start gap-3">
          <AlertTriangle
            className="h-5 w-5 flex-shrink-0 text-destructive"
            aria-hidden
          />
          <div className="flex-1 space-y-2">
            <p className="font-medium text-destructive">
              API unreachable — could not list data sources
            </p>
            <p className="text-muted-foreground">{sourcesError}</p>
            <Button size="sm" variant="outline" onClick={() => refreshSources()}>
              Retry
            </Button>
          </div>
        </div>
      </div>
    );
  }

  if (sources.length === 0) {
    return (
      <EmptyState
        icon={Upload}
        title="No data uploaded yet"
        description="Upload a trading statement to get started with portfolio analytics."
        actionLabel="Go to Upload"
        actionHref="/upload"
      />
    );
  }

  if (error) {
    return (
      <div
        role="alert"
        className="border border-destructive/40 bg-destructive/5 p-6 text-sm"
      >
        <div className="flex items-start gap-3">
          <AlertTriangle
            className="h-5 w-5 flex-shrink-0 text-destructive"
            aria-hidden
          />
          <div className="flex-1 space-y-2">
            <p className="font-medium text-destructive">
              Could not load dashboard data
            </p>
            <p className="text-muted-foreground">{error}</p>
            <Button size="sm" variant="outline" onClick={retry}>
              Retry
            </Button>
          </div>
        </div>
      </div>
    );
  }

  if (loading || !summary) return <LoadingSkeleton />;

  return (
    <div className="space-y-6">
      {/* KPI Strip */}
      <KpiStrip data={summary} />

      {/* Row 1: Performance + Risk */}
      <div className="grid gap-6 lg:grid-cols-[3fr_2fr]">
        <PerformancePanel data={equityCurve} />
        <RiskPanel data={summary} />
      </div>

      {/* Row 2: Attribution + Exposure */}
      <div className="grid gap-6 lg:grid-cols-[55fr_45fr]">
        <AttributionPanel sourceId={activeSourceId!} />
        <ExposurePanel data={exposure} />
      </div>

      {/* Row 3: Drift + Recent Trades */}
      <div className="grid gap-6 lg:grid-cols-2">
        <DriftAlertsPanel data={drift} />
        <RecentTradesPanel data={trades} onTagged={retry} />
      </div>
    </div>
  );
}
