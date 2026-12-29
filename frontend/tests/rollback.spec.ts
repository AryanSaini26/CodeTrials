import { expect, test } from "@playwright/test";

test("inspect a silent change and its repair, then reproduce each saved case", async ({page}) => {
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.goto("/rollback/index.html");
  const heading = page.locator("#heading");
  const status = page.locator("#status");
  const toggle = page.locator("#switch");
  await expect(status).toHaveText("Failed");
  await expect(heading).toContainText("urgent");
  await expect(page.locator("#matrix tr")).toHaveCount(6);
  await expect(page.locator("#matrix tr").last()).toContainText("Changed");
  await toggle.focus();
  await page.keyboard.press("Enter");
  await expect(toggle).toBeFocused();
  await expect(status).toHaveText("Passed");
  await expect(page.locator("#cmd")).toContainText("preserving_job.py");
  await page.getByRole("link",{name:"Review all paths"}).click();
  await expect(page.locator("#paths")).toBeFocused();
  for (const [name, result, routes] of [["Test plan","Failed",6],["Billing approval","Inconclusive",2],["Token budget","Passed",6]] as const) {
    await page.getByRole("link",{name}).click();
    await expect(status).toHaveText(result);
    await expect(page.locator("#matrix tr")).toHaveCount(routes);
    if (name !== "Token budget") {
      await toggle.click();
      await expect(status).toHaveText("Passed");
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  }
  await expect(toggle).toBeHidden();
  await expect(page.locator("#cmd")).toContainText("sdk.py");
  await page.reload();
  await expect(page.locator("#trace")).toContainText("Blocked");
  await expect(page.locator("#proof")).toHaveAttribute("href", /pydantic-ai.json$/);
  await page.evaluate(() => Object.defineProperty(navigator, "clipboard",{value:undefined}));
  await page.locator("#copy").click();
  await expect(page.locator("#message")).toContainText("selected");
  expect(errors).toEqual([]);
});
