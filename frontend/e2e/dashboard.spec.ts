import { test, expect } from "@playwright/test";

test("trade month, chart table, sorting and CSV", async ({ page }) => {
  await page.goto("/");
  const first = page.locator(".kpi strong").first();
  await expect(first).toContainText("$");
  const before = await first.innerText();
  await page.getByLabel("Trade month").selectOption({ index: 1 });
  await expect(first).not.toHaveText(before);
  await page.getByRole("button", { name: "3Y" }).click();
  await page.getByRole("button", { name: "Show values" }).click();
  await expect(page.locator(".plot tbody tr")).toHaveCount(36);
  await page.getByText("View all markets").click();
  await page.getByRole("button", { name: "Market", exact: true }).click();
  await expect(page.locator(".markets tbody tr").first()).toContainText(
    "Australia",
  );
  const file = page.waitForEvent("download");
  await page.getByText("Export CSV").click();
  expect((await file).suggestedFilename()).toMatch(
    /^exportiq-markets-\d{4}-\d{2}.csv$/,
  );
});

test("search, indicator history, report and evidence", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".markets")).toBeVisible();
  const search = page.getByRole("searchbox");
  await search.fill("nothing");
  await expect(page.getByText("No matching markets")).toBeVisible();
  await search.fill("Japan");
  await search.press("Enter");
  await page.getByLabel("Indicator", { exact: true }).selectOption("fx");
  await expect(page.getByText(/CAD per JPY/)).toBeVisible();
  await page.getByRole("button", { name: "Show values" }).click();
  await expect(page.locator(".plot tbody tr").first()).toContainText(
    /\d\.\d{5}/,
  );
  await page.getByText("Read report").click();
  await expect(page.locator("article")).toContainText("Japan");
  await expect(page.locator("article")).toContainText("[1]");
  await page.getByText("Data sources and assumptions").click();
  await expect(page.locator(".source-grid section")).toHaveCount(3);
});

test("comparison, relative weights and sensitivity", async ({ page }) => {
  await page.goto("/#compare");
  await page.getByRole("button", { name: "Japan" }).click();
  await page.getByLabel("Compare indicator").selectOption("growth");
  await expect(page.locator(".bar")).toHaveCount(4);
  await page.getByRole("link", { name: "Risk analysis" }).click();
  await page.getByLabel("Select market").selectOption("BRA");
  await expect(page.locator(".assessment h2")).toHaveText("Brazil");
  await page.getByLabel("FX volatility weight").press("End");
  await expect(page.locator("tbody")).toContainText("60.6%");
  await expect(page.locator(".assessment")).toContainText("Illustrative");
  await page.getByText("Reset").click();
  await expect(page.locator("tbody")).toContainText("35.0%");
});

test("mobile navigation and table containment", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  await expect(page.locator(".donut")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    375,
  );
  await page.getByLabel("Open navigation").click();
  await page.getByRole("link", { name: "Country explorer" }).click();
  await expect(page.getByText("Market assessment")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    375,
  );
});

test("empty state and error recovery", async ({ page }) => {
  await page.route(
    "**/api/overview",
    (route) => route.fulfill({ json: { markets: [], timeline: [] } }),
    { times: 1 },
  );
  await page.goto("/");
  await expect(page.getByText(/No data loaded/)).toBeVisible();
  await page.route(
    "**/api/overview",
    (route) => route.fulfill({ status: 503 }),
    { times: 1 },
  );
  await page.getByText("Retry").click();
  await expect(page.getByText(/Data unavailable/)).toBeVisible();
  await page.getByText("Retry").click();
  await expect(page.locator(".markets")).toBeVisible();
});
