export interface UploadResponse {
  source_id: number;
  filename: string;
  trade_count: number;
  position_count: number;
  snapshot_count: number;
  date_range: [string, string] | null;
}

export interface DataSource {
  id: number;
  filename: string;
  file_type: "html" | "htm" | "csv" | "tsv";
  uploaded_at: string | null;
}

export interface Trade {
  id: number;
  ticket: string;
  symbol: string;
  asset_class: string;
  direction: "long" | "short";
  volume: number;
  open_time: string;
  close_time: string;
  open_price: number;
  close_price: number;
  commission: number;
  swap: number;
  profit: number;
  strategy_tag: string | null;
}

export interface MetricsSummary {
  total_trades: number;
  total_pnl: number;
  win_rate: number;
  avg_win: number;
  avg_loss: number;
  profit_factor: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown_pct: number;
  max_drawdown_peak_date: string | null;
  max_drawdown_trough_date: string | null;
  annualized_volatility: number;
  calmar_ratio: number;
  expectancy: number;
}

export interface EquityCurvePoint {
  date: string;
  equity: number;
  balance: number;
  drawdown_pct: number;
}

export interface PnlAttributionItem {
  group: string;
  pnl: number;
  trade_count: number;
  win_rate: number;
  trade_ids: number[];
}

export interface ExposureItem {
  group: string;
  weight: number;
  pnl: number;
  trade_count: number;
}

export interface DriftAlert {
  metric: string;
  description: string;
  current_value: number;
  baseline_value: number;
  change_pct: number;
  severity: "low" | "medium" | "high";
}

export interface ToolCall {
  tool_name: string;
  input: Record<string, unknown>;
  result: Record<string, unknown>;
}

export interface QueryResponse {
  answer: string;
  tool_calls: ToolCall[];
  source_trade_ids: number[];
}

export interface AuditTrail {
  metric_id: number;
  metric_name: string;
  metric_value: number;
  parameters: Record<string, unknown> | null;
  computed_at: string;
  source_trades: Trade[];
}
