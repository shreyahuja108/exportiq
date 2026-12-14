import { test, expect } from "@playwright/test";

test("forecast comparison, calendar and interval", async ({ page }) => {
  await page.goto("/#forecast/JPN");
  await expect(page.getByText("Model evaluation")).toBeVisible();
  await page.getByLabel("Trade flow").selectOption("imports");
  await page.getByRole("button", { name: "12 months" }).click();
  await expect(page.locator(".science tbody tr")).toHaveCount(4);
  await expect(page.locator(".selected")).toHaveCount(1);
  await expect(page.locator(".recharts-area-area").first()).toBeVisible();
  await page.getByText("Show values").click();
  await expect(page.locator(".plot tbody tr")).toHaveCount(36);
  await expect(page.locator(".plot tbody tr").last()).toContainText("$");
});

test("anomaly thresholds and explanations", async ({ page }) => {
  await page.goto("/#anomalies/GBR");
  await page.getByLabel("MAD threshold").selectOption("2");
  await page.getByLabel("Isolation threshold").selectOption("0.55");
  await expect(page.locator(".reason").first()).toBeVisible({ timeout: 15000 });
  await expect(
    page.locator(".recharts-scatter-symbol:visible").first(),
  ).toBeVisible();
  await page.getByText("Show values").click();
  await expect(
    page.locator(".plot tbody tr").filter({ hasText: "Yes" }).first(),
  ).toBeVisible();
});

test("currency scenario to analyst", async ({ page }) => {
  await page.goto("/#stress/USA");
  await page.getByLabel("Hedged share % A").fill("100");
  await page.getByRole("button", { name: "Compare scenarios" }).click();
  await expect(
    page.locator("tbody tr").first().locator("td").nth(5),
  ).toHaveText("0.00");
  await page.getByText("Explain A").click();
  await page.getByText("Ask analyst").click();
  await expect(page.locator("article")).toContainText("net change +0.00");
  await page.getByText("Remove scenario").click();
  await page.getByText("Compare GDP and inflation").click();
  await page.getByLabel("Second market").selectOption("JPN");
  await page.getByText("Ask analyst").click();
  await expect(page.locator("article")).toContainText("World Bank");
  await expect(page.locator("article")).toContainText("JPN");
});

test("portfolio constraints, valid comparison and explanation", async ({
  page,
}) => {
  await page.goto("/#diversify");
  await page.getByLabel("United States proposed").fill("60");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Recalculate" }),
  ).toBeDisabled();
  await page.getByLabel("China proposed").fill("20");
  await page.getByRole("button", { name: "Recalculate" }).click();
  await expect(page.getByText("HHI change", { exact: false })).toContainText(
    "-2,400",
  );
  await page.getByText("Explain allocation").click();
  await page.getByText("Ask analyst").click();
  await expect(page.locator("article")).toContainText("HHI changes");
});

test("pipeline history and mobile containment", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  for (const [route, ready] of [
    ["pipeline", ".execution table"],
    ["forecast", ".model-summary"],
    ["stress", ".science"],
    ["diversify", ".totals"],
    ["analyst", ".question"],
    ["anomalies", ".plot"],
  ]) {
    await page.goto("/#" + route);
    await expect(page.locator(ready).first()).toBeVisible({ timeout: 15000 });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      route,
    ).toBe(375);
  }
});
