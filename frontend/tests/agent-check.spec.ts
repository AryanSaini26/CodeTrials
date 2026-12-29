import { expect, test } from "@playwright/test";
import path from "node:path";

test("compare the approval, restart and result, then keep the explicit null", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/agent-check");
  await expect(page.locator("#title")).toHaveText("Two extra expenses");
  await expect(page.locator("#observed .extra")).toHaveCount(2);
  await page.locator("[data-stage=approved]").click();
  await expect(page.locator("#observed .extra")).toHaveCount(0);
  await page.locator("[data-stage=restored]").click();
  await expect(page.locator("#observed .extra")).toHaveCount(2);
  const fix = page.locator("#repair");
  await fix.focus();
  await page.keyboard.press("Enter");
  await expect(fix).toBeFocused();
  await expect(page.locator("#title")).toContainText("Only uncategorized");
  await expect(page.locator("#command")).toContainText(
    '--new "$d/preserve.py"',
  );
  await page.reload();
  await expect(page.locator("#seen-count")).toHaveText("2 rows");
  for (const [id, result] of [
    ["unfiltered", "All four"],
    ["first_two", "first two"],
    ["both_limits", "rejected"],
  ]) {
    await page.locator('[data-case="' + id + '"]').click();
    await expect(page.locator("#title")).toContainText(result);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  }
  await page.locator("#reset").click();
  await expect(page.locator("#seen-count")).toHaveText("4 rows");
  await page.evaluate(() =>
    Object.defineProperty(navigator, "clipboard", { value: undefined }),
  );
  await page.locator("#copy").click();
  await expect(page.locator("#copy-status")).toContainText("selected");
  expect(errors).toEqual([]);
});

test("inspect recorded SDK observations, then load a local report without transmitting it", async ({
  page,
}) => {
  await page.goto("/agent-check/index.html");
  const select = page.locator("#runs");
  const rows = page.locator("#matrix");
  await expect(rows.getByText("Repaired")).toHaveCount(3);
  await select.selectOption("fastmcp-regression");
  await expect(rows.getByText("Regressed")).toHaveCount(2);
  await select.selectOption("fastmcp-fix");
  await expect(rows.getByText("Repaired")).toHaveCount(2);
  await select.selectOption("stratum");
  await expect(rows.getByText("Passed")).toHaveCount(3);
  const requests: string[] = [];
  page.on("request", (r) => requests.push(r.method()));
  const file = page.locator("#file");
  await file.setInputFiles(
    path.resolve("../benchmarks/agent-check/agents.json"),
  );
  await expect(select).toHaveValue("local");
  await expect(page.locator("#evidence")).toBeHidden();
  await expect(rows.getByText("Repaired")).toHaveCount(3);
  for (const input of [
    "{}",
    '{"format":"codetrials.agent-check.v1","requests":[null]}',
    "x".repeat(262145),
  ]) {
    await file.setInputFiles({
      name: "bad.json",
      mimeType: "application/json",
      buffer: Buffer.from(input),
    });
    await expect(page.locator("#file-status")).toContainText("Could not load");
    await expect(rows.getByText("Repaired")).toHaveCount(3);
  }
  expect(requests).toEqual([]);
});
