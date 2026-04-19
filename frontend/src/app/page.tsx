"use client";

import { useEffect, useState } from "react";
import { Upload } from "lucide-react";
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
  const { sources, activeSourceId, isLoading: sourcesLoading } = useSource();
  const [summary, setSummary] = useState<MetricsSummary | null>(null);
  const [equityCurve, setEquityCurve] = useState<EquityCurvePoint[]>([]);
  const [exposure, setExposure] = useState<ExposureItem[]>([]);
  const [drift, setDrift] = useState<DriftAlert[]>([]);
  const [trades, setTrades] = useState<Trade[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (activeSourceId === null) return;

    const controller = new AbortController();
    setLoading(true);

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
          console.error("Failed to load dashboard data:", err);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [activeSourceId]);

  if (sourcesLoading) return <LoadingSkeleton />;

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
        <RecentTradesPanel data={trades} />
      </div>
    </div>
  );
}
