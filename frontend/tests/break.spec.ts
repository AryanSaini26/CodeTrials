import { expect, test } from "@playwright/test";

test("break all three patches, repair each, export a score and persist progress", async ({ page }) => {
  await page.goto("/break/index.html");
  const button = (name: string) => page.getByRole("button", { name });
  await button("How to play").click();
  await page.keyboard.press("Escape");
  for (const [i, totals] of [
    "Patch $200 · Expected $100",
    "Patch $0 · Expected $80",
    "Patch $80 · Expected $60",
  ].entries()) {
    await button("Run test").click();
    await expect(page.locator("#msg")).toContainText("Both returned");
    if (i === 0) {
      await button("Add row to payments").click();
      await page.getByLabel("payments 1 status").selectOption("paid");
    }
    if (i === 1) await page.getByLabel("refunds 1 order_id").selectOption("null");
    if (i === 2) {
      await page.getByLabel("deliveries 2 event").selectOption("A");
      await page.getByLabel("deliveries 2 amount").selectOption("20");
    }
    await button("Run test").click();
    await expect(page.locator("#result")).toHaveText(totals);
    await expect(page.locator("#grade")).toContainText("MINIMUM");
    await button("Fix the SQL").click();
    await button("Check 101").click();
    await expect(page.locator("#verdict")).toContainText("failed");
    await button("Show solution").click();
    await button("Check 101").click();
    await expect(page.locator("#verdict")).toContainText("101 datasets passed");
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    if (!i) {
      const download = page.waitForEvent("download");
      await button("Save score").click();
      expect((await download).suggestedFilename()).toMatch(/charge.png$/);
    }
    await page.locator("#next").click();
    if (i < 2) await expect(page.locator("#win")).toBeHidden();
  }
  await expect(page.getByRole("dialog")).toContainText("All three solved");
  await page.reload();
  await expect(page.locator("#progress")).toHaveText("3 / 3 · Results");
});

test("deep links, reset, invalid fixes and spoiler-free native sharing", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "share", {
      value: async (payload: ShareData) => {
        document.body.dataset.shared = JSON.stringify(payload);
      },
    });
  });
  await page.goto("/break/index.html#refund");
  await expect(page.locator("#title")).toHaveText("Missing Refund");
  await page.locator("#hint").click();
  await expect(page.locator("#tip")).toBeVisible();
  await page.locator("#invite").click();
  await expect(page.locator("body")).toHaveAttribute("data-shared", /#refund/);
  await page.locator("#refunds-1-1").selectOption("null");
  await page.locator("#run").click();
  await page.locator("#repair").click();
  await page.locator("#edit").fill("SELECT 1; SELECT 2;");
  await page.locator("#verify").click();
  await expect(page.locator("#verdict")).toContainText("one SELECT");
  await page.locator("#reset").click();
  await expect(page.locator("#refunds-1-1")).toHaveValue("1");
  await expect(page.locator("#win")).toBeHidden();
});

test("one edit breaks the first patch without changing the starter", async ({ page }) => {
  await page.goto("/break/index.html");
  await page.locator("#run").click();
  await expect(page.locator("#msg")).toContainText("Both returned $100. Add a row to payments");
  await page.getByRole("button", { name: "Add row to payments" }).click();
  await page.locator("#run").click();
  await expect(page.locator("#result")).toHaveText("Patch $200 · Expected $100");
});

test("retry bonus distinguishes ties, distinct failures and resets", async ({ page }) => {
  await page.goto("/break/index.html#retry");
  await page.locator("#deliveries-1-2").selectOption("20");
  await page.locator("#deliveries-2-1").selectOption("A");
  await page.locator("#run").click();
  await expect(page.locator("#bonus-score")).toHaveText("3 of 3 queries broken");
  await expect(page.locator("#totals dd")).toHaveText(["$20", "$80", "$80", "$60"]);
  const add = page.getByRole("button", { name: "Add row to deliveries" });
  await add.click();
  await expect(page.locator("#bonus")).toBeHidden();
  await page.locator("#deliveries-3-2").selectOption("90");
  await add.click();
  await page.locator("#deliveries-4-1").selectOption("B");
  await page.locator("#deliveries-4-2").selectOption("20");
  await page.locator("#run").click();
  await expect(page.locator("#totals dd")).toHaveText(["$40", "$190", "$170", "$110"]);
  await expect(page.locator("#bonus-tip")).toContainText("Perfect");
  await page.locator("#reset").click();
  await expect(page.locator("#bonus")).toBeHidden();
});
