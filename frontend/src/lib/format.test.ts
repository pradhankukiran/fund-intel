import { describe, expect, it } from "vitest";

import {
  formatCompactCurrency,
  formatCurrency,
  formatPercent,
  formatRatio,
  pnlColor,
} from "./format";

describe("formatCurrency", () => {
  it("prints two decimals with $ sign", () => {
    expect(formatCurrency(1234.5)).toBe("$1,234.50");
  });
  it("handles negative values", () => {
    expect(formatCurrency(-42)).toBe("-$42.00");
  });
});

describe("formatCompactCurrency", () => {
  it("uses M for millions and k for thousands", () => {
    expect(formatCompactCurrency(1_500_000)).toBe("$1.50M");
    expect(formatCompactCurrency(2500)).toBe("$2.5k");
    expect(formatCompactCurrency(99)).toBe("$99.00");
  });
});

describe("formatPercent", () => {
  it("multiplies by 100 and appends %", () => {
    expect(formatPercent(0.1234)).toBe("12.34%");
  });
});

describe("formatRatio", () => {
  it("renders — when value is null (undefined profit factor)", () => {
    expect(formatRatio(null)).toBe("—");
  });
  it("renders — when value is not finite", () => {
    expect(formatRatio(Infinity)).toBe("—");
    expect(formatRatio(NaN)).toBe("—");
  });
  it("rounds finite values to two decimals by default", () => {
    expect(formatRatio(1.2345)).toBe("1.23");
  });
  it("honors custom precision", () => {
    expect(formatRatio(1.2345, 4)).toBe("1.2345");
  });
});

describe("pnlColor", () => {
  it("classifies positive/negative/zero", () => {
    expect(pnlColor(1)).toBe("text-profit");
    expect(pnlColor(-1)).toBe("text-loss");
    expect(pnlColor(0)).toBe("text-muted-foreground");
  });
});
