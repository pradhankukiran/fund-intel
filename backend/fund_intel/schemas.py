from datetime import datetime

from pydantic import BaseModel, Field


# --- Upload ---
class UploadResponse(BaseModel):
    source_id: int
    filename: str
    trade_count: int
    position_count: int
    snapshot_count: int
    date_range: tuple[str, str] | None = None


class StrategyTagRequest(BaseModel):
    trade_ids: list[int] = Field(..., min_length=1, max_length=1000)
    strategy: str = Field(..., min_length=1, max_length=100)


# --- Trade ---
class TradeOut(BaseModel):
    id: int
    ticket: str
    symbol: str
    asset_class: str
    direction: str
    volume: float
    open_time: datetime
    close_time: datetime
    open_price: float
    close_price: float
    commission: float
    swap: float
    profit: float
    strategy_tag: str | None = None

    model_config = {"from_attributes": True}


# --- Metrics ---
class MetricsSummary(BaseModel):
    total_trades: int
    total_pnl: float
    win_rate: float
    avg_win: float
    avg_loss: float
    # `None` means "undefined" (no losses → division by zero). UI should render "—".
    profit_factor: float | None
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown_pct: float
    max_drawdown_peak_date: str | None = None
    max_drawdown_trough_date: str | None = None
    annualized_volatility: float
    calmar_ratio: float
    expectancy: float


class EquityCurvePoint(BaseModel):
    date: str
    equity: float
    balance: float
    drawdown_pct: float


class PnlAttributionItem(BaseModel):
    group: str
    pnl: float
    trade_count: int
    win_rate: float
    trade_ids: list[int]


class ExposureItem(BaseModel):
    group: str
    weight: float
    pnl: float
    trade_count: int


class AssetClassBreakdownItem(BaseModel):
    asset_class: str
    pnl: float
    trade_count: int
    pct_of_total: float


class DriftAlert(BaseModel):
    metric: str
    description: str
    current_value: float
    baseline_value: float
    change_pct: float
    severity: str  # low, medium, high


# --- NL Query ---
class QueryRequest(BaseModel):
    question: str = Field(..., max_length=10000)
    source_id: int | None = None


class ToolCall(BaseModel):
    tool_name: str
    input: dict
    result: dict


class QueryResponse(BaseModel):
    answer: str
    tool_calls: list[ToolCall] = []
    source_trade_ids: list[int] = []


# --- Audit ---
class AuditTrail(BaseModel):
    metric_id: int
    metric_name: str
    metric_value: float
    parameters: dict | None = None
    computed_at: datetime
    source_trades: list[TradeOut]


# --- Tear Sheet ---
class TearSheetPreview(BaseModel):
    html: str
