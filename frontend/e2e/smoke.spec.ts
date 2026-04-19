import { expect, test } from "@playwright/test";

/**
 * Minimal end-to-end smoke that exercises the app shell without Claude/Anthropic.
 *
 * Requires:
 *   - Backend running at http://localhost:8000 (via `uv run uvicorn fund_intel.main:app`).
 *   - Postgres running (via `docker compose up -d db`).
 *
 * The UI should render even if the backend returns empty lists (e.g. no uploads yet).
 */

test.describe("smoke", () => {
  test("dashboard route renders or shows the empty state", async ({ page }) => {
    await page.goto("/");
    // Either the loading skeleton settles into the empty state (no uploads yet)
    // or into the full dashboard. Either is an acceptable smoke outcome.
    await expect(
      page.getByText(/no data uploaded yet|Total PnL|API unreachable/i),
    ).toBeVisible({ timeout: 15_000 });
  });

  test("upload route shows the dropzone", async ({ page }) => {
    await page.goto("/upload");
    await expect(
      page.getByText(/drop mt5 statement or csv here/i),
    ).toBeVisible();
    await expect(
      page.getByRole("button", { name: /upload statement file/i }),
    ).toBeVisible();
  });

  test("query route shows the input", async ({ page }) => {
    await page.goto("/query");
    await expect(page.getByPlaceholder(/ask a question/i)).toBeVisible();
  });

  test("tearsheet route renders", async ({ page }) => {
    await page.goto("/tearsheet");
    // Either the tearsheet iframe (if data exists) or an empty/no-source notice.
    await expect(
      page.getByText(/tear sheet|no data|select a source/i),
    ).toBeVisible({ timeout: 15_000 });
  });
});
