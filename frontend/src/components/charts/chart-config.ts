// Flat enterprise chart palette — no gradients, no dark-theme forks.
export const CHART_COLORS = {
  teal: "#0d9488",
  blue: "#4f6bed",
  emerald: "#10a360",
  amber: "#ca8a04",
  coral: "#e04545",
} as const;

export const CHART_PALETTE = [
  CHART_COLORS.teal,
  CHART_COLORS.blue,
  CHART_COLORS.emerald,
  CHART_COLORS.amber,
  CHART_COLORS.coral,
];

export const PROFIT_COLOR = CHART_COLORS.emerald;
export const LOSS_COLOR = CHART_COLORS.coral;

export const GRID_STROKE = "#e5e7eb";
export const AXIS_TICK = { fontSize: 11, fill: "#6b7280" };

// Flat fills instead of linearGradient — user preference is no gradients.
export const AREA_FILL_TEAL = { color: CHART_COLORS.teal, opacity: 0.12 };
export const AREA_FILL_LOSS = { color: CHART_COLORS.coral, opacity: 0.12 };
