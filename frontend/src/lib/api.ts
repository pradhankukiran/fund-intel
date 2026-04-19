import type {
  AssetClassBreakdownItem,
  DataSource,
  DriftAlert,
  EquityCurvePoint,
  ExposureItem,
  MetricsSummary,
  PnlAttributionItem,
  QueryResponse,
  Trade,
  UploadResponse,
} from "./types";

const API_FALLBACK = "http://localhost:8000/api";
const API = process.env.NEXT_PUBLIC_API_URL ?? API_FALLBACK;

if (typeof window !== "undefined" && !process.env.NEXT_PUBLIC_API_URL) {
  // Warn once in the browser so misconfigured prod builds are visible.
  // eslint-disable-next-line no-console
  console.warn(
    `NEXT_PUBLIC_API_URL not set — falling back to ${API_FALLBACK}. ` +
      "Set it at build time for deployed environments.",
  );
}

async function fetchJSON<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

// Upload
export async function uploadFile(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  return fetchJSON<UploadResponse>("/upload", { method: "POST", body: form });
}

export async function tagStrategy(tradeIds: number[], strategy: string): Promise<{ updated: number }> {
  return fetchJSON<{ updated: number }>("/upload/tag-strategy", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ trade_ids: tradeIds, strategy }),
  });
}

// Sources
export async function getSources(): Promise<DataSource[]> {
  return fetchJSON<DataSource[]>("/sources");
}

// Trades
export async function getTrades(params?: {
  source_id?: number;
  symbol?: string;
  strategy?: string;
}): Promise<Trade[]> {
  const sp = new URLSearchParams();
  if (params?.source_id) sp.set("source_id", String(params.source_id));
  if (params?.symbol) sp.set("symbol", params.symbol);
  if (params?.strategy) sp.set("strategy", params.strategy);
  return fetchJSON<Trade[]>(`/trades?${sp}`);
}

// Metrics
export async function getMetricsSummary(sourceId: number): Promise<MetricsSummary> {
  return fetchJSON<MetricsSummary>(`/metrics/summary?source_id=${sourceId}`);
}

export async function getEquityCurve(sourceId: number): Promise<EquityCurvePoint[]> {
  return fetchJSON<EquityCurvePoint[]>(`/metrics/equity-curve?source_id=${sourceId}`);
}

export async function getPnlAttribution(
  sourceId: number,
  by = "symbol"
): Promise<PnlAttributionItem[]> {
  return fetchJSON<PnlAttributionItem[]>(
    `/metrics/pnl-attribution?source_id=${sourceId}&by=${by}`
  );
}

export async function getExposure(sourceId: number): Promise<ExposureItem[]> {
  return fetchJSON<ExposureItem[]>(`/metrics/exposure?source_id=${sourceId}`);
}

export async function getAssetClassBreakdown(
  sourceId: number,
): Promise<AssetClassBreakdownItem[]> {
  return fetchJSON<AssetClassBreakdownItem[]>(
    `/metrics/asset-class-breakdown?source_id=${sourceId}`,
  );
}

export async function getDrift(
  sourceId: number,
  lookbackDays = 90
): Promise<DriftAlert[]> {
  return fetchJSON<DriftAlert[]>(
    `/metrics/drift?source_id=${sourceId}&lookback_days=${lookbackDays}`
  );
}

// NL Query
export async function postQuery(
  question: string,
  sourceId?: number
): Promise<QueryResponse> {
  return fetchJSON<QueryResponse>("/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, source_id: sourceId }),
  });
}

// Tearsheet
export function getTearSheetPreviewUrl(sourceId: number): string {
  return `${API}/tearsheet/preview?source_id=${sourceId}`;
}

export function getTearSheetDownloadUrl(sourceId: number): string {
  return `${API}/tearsheet/download?source_id=${sourceId}`;
}
