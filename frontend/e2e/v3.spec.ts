import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("archive, historical month and report evidence stay together", async ({
  page,
}) => {
  const { active } = await (await page.request.get("/api/vintages")).json();
  await page.goto("/#overview/JPN");
  await page.getByLabel("Data vintage").selectOption(active);
  await expect(page.getByText(/release dates unknown/)).toBeVisible();
  const month = page.getByLabel("Trade month");
  await month.selectOption({ index: 4 });
  await expect(page.getByText(/· Clear/)).toBeVisible();
  const selected = await month.inputValue();
  await page.getByRole("link", { name: "Intelligence reports" }).click();
  const report = await (
    await page.request.get(
      "/api/reports/JPN?period=" + selected + "&vintage=" + active,
    )
  ).json();
  const article = page.locator("article");
  await expect(article).toContainText(active);
  await expect(article).toContainText(report.sections["Market overview"]);
  await expect(article).toContainText("JPN/exports/" + selected);
  await expect(page.getByLabel("Data vintage")).toHaveValue(active);
});

test("unsupported analyst requests abstain and observed amounts have dated sources", async ({
  page,
}) => {
  await page.goto("/#analyst/JPN");
  await page.getByLabel("Second market").selectOption("");
  await page.getByLabel("Market question").fill("Forecast population");
  await page.getByText("Ask analyst").click();
  await expect(page.locator("article")).toContainText("No supporting evidence");
  await page.getByLabel("Market question").fill("Compare GDP and inflation");
  await page.getByLabel("Market question").press("Enter");
  const market = await (await page.request.get("/api/countries/JPN")).json();
  await expect(page.locator("article")).toContainText(
    "JPN/inflation/" + market.dates.inflation,
  );
  await expect(page.locator("article")).toContainText(
    "Inflation " + market.inflation.toFixed(2) + "%",
  );
});

test("keyboard navigation, signed comparisons and persistent risk assumptions", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.locator(".donut")).toBeVisible();
  await page.keyboard.press("Control+k");
  await page.keyboard.type("Japan");
  await page.keyboard.press("Enter");
  await expect(page.getByLabel("Select market")).toHaveValue("JPN");
  await page.getByRole("link", { name: "Market comparison" }).click();
  await page.getByLabel("Compare indicator").selectOption("yoy");
  await expect(page.locator(".bar.signed")).toHaveCount(3);
  await page.getByLabel("Comparison periods").selectOption("common");
  await page.getByRole("link", { name: "Risk analysis" }).click();
  await expect(page.getByLabel("Comparison periods")).toHaveValue("common");
  await page.getByLabel("GDP growth weight").press("End");
  await expect(page.locator(".rank-list")).toContainText("100 / 35 / 35");
  await expect(page.getByText(/Rank range/)).toBeVisible();
  await page.getByRole("link", { name: "Intelligence reports" }).click();
  await expect(page.locator("article")).toContainText("100 / 35 / 35");
});

test("historical error band and single origin warning on mobile", async ({
  page,
}) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/#forecast/BRA");
  await page.getByRole("button", { name: "12 months" }).click();
  await expect(page.getByRole("note")).toContainText("1 test origin.");
  await expect(page.getByRole("note")).toContainText("90% target vs");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    375,
  );
});

test("synthetic calendar hole stays visible and source coverage is dated", async ({
  page,
}) => {
  await page.route("**/api/countries/JPN/history", async (route) => {
    const response = await route.fetch();
    const json = await response.json();
    json.exports.splice(2, 1);
    await route.fulfill({ json });
  });
  await page.goto("/#explorer/JPN");
  await expect(page.getByText(/missing periods/)).toBeVisible();
  await page.getByRole("button", { name: "Show values" }).click();
  await expect(page.locator(".plot tbody tr").nth(2)).toContainText("—");
  await page.getByRole("link", { name: "Data & methodology" }).click();
  await expect(page.getByText(/Latest period ended/)).toHaveCount(3);
  await expect(page.getByRole("link", { name: "SP.POP.TOTL" })).toHaveAttribute(
    "href",
    /indicator\/SP.POP.TOTL$/,
  );
});

test("CSV numeric cells and vintage match the overview API", async ({
  page,
}) => {
  await page.goto("/");
  const summary = await (await page.request.get("/api/overview")).json();
  const download = page.waitForEvent("download");
  await page.getByText("Export CSV").click();
  const rows = (await readFile(await (await download).path(), "utf8"))
    .split("\r\n")
    .slice(1);
  expect(rows).toHaveLength(summary.markets.length);
  for (const row of rows) {
    const cells = row.split(",");
    const m = summary.markets.find(
      (x: { name: string }) => x.name === cells[0],
    );
    expect(cells.slice(1, 15)).toEqual(
      [
        summary.period,
        m.exports,
        m.imports,
        m.yoy,
        m.growth,
        m.dates.growth,
        m.inflation,
        m.dates.inflation,
        m.volatility,
        m.dates.fx,
        m.risk,
        m.opportunity,
        m.dates.imports,
        summary.vintage,
      ].map((x) => (x == null ? "" : String(x))),
    );
  }
});

test("archive comparison distinguishes unchanged data from revisions", async ({
  page,
}) => {
  await page.goto("/#pipeline");
  const { active } = await (await page.request.get("/api/vintages")).json();
  await page.getByLabel("Data vintage").selectOption(active);
  await expect(
    page.getByText(/added 0 · removed 0 · revised 0 · unchanged 8959/),
  ).toBeVisible();
});

test("signed bars extend to opposite sides of zero on a synthetic fixture", async ({
  page,
}) => {
  await page.route("**/api/compare?*", async (route) => {
    const response = await route.fetch();
    const json = await response.json();
    json[0].growth = -2;
    json[1].growth = 2;
    json[2].growth = 0;
    await route.fulfill({ json });
  });
  await page.goto("/#compare");
  await page.getByLabel("Compare indicator").selectOption("growth");
  const bars = page.locator(".bar.signed > div > div");
  await expect(bars).toHaveCount(3);
  expect(
    await bars.evaluateAll((nodes) =>
      nodes.map((n) => [
        (n as HTMLElement).style.marginLeft,
        (n as HTMLElement).style.width,
      ]),
    ),
  ).toEqual([
    ["0%", "50%"],
    ["50%", "50%"],
    ["50%", "0%"],
  ]);
});
