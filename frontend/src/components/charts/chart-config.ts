// Chart colors that work on both light and dark backgrounds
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

export const AREA_GRADIENT_TEAL = {
  start: { color: CHART_COLORS.teal, opacity: 0.2 },
  end: { color: CHART_COLORS.teal, opacity: 0.02 },
};

export const AREA_GRADIENT_LOSS = {
  start: { color: CHART_COLORS.coral, opacity: 0.15 },
  end: { color: CHART_COLORS.coral, opacity: 0.02 },
};
