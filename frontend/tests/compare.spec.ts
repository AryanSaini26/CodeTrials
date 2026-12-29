import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import path from "node:path";

test("review a decision in time order, then choose an outcome without posting", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/compare");
  await expect(page.locator("#question")).toContainText("MRR alone");
  await expect(page.locator("#path")).toContainText("/status");
  await expect(page.locator("#test")).toBeDisabled();
  await page.getByRole("button", { name: "NDCG alone" }).click();
  await expect(page.locator("#status")).toContainText("Same outcome");
  await page.getByRole("button", { name: "No metrics" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#path")).toContainText("/stage");
  await expect(page.getByRole("button", { name: "No metrics" })).toBeFocused();
  await page.selectOption("#example", "early");
  await expect(page.locator("#guidance")).toContainText(
    "miss an earlier decision",
  );
  await page.locator("#decision").selectOption("review-0");
  const pending = page.waitForEvent("download");
  await page.locator("#draft").click();
  const record = JSON.parse(
    await readFile(await (await pending).path(), "utf8"),
  );
  expect(record.history[0]).toMatchObject({
    status: "proposed",
    expected: { exposes_exception: false },
  });
  await page.locator("#cases [data-id=type]").click();
  await expect(page.locator("#guidance")).toContainText("No matching decision");
  await page.selectOption("#example", "late");
  await page.locator("#cases [data-id=type]").click();
  await expect(page.locator("#guidance")).toContainText("first proposal");
  await expect(page.locator("#test")).toBeDisabled();
  expect(errors).toEqual([]);
});

test("compare local JSON safely and export a runnable test", async ({
  page,
}) => {
  await page.goto("/compare/index.html");
  const sent: string[] = [];
  page.on("request", (request) => sent.push(request.url()));
  await page.locator("#edit").click();
  await page.locator("#own-input").fill('{"a":1,"a":2}');
  await page.getByRole("button", { name: "Compare results" }).click();
  await expect(page.locator("#problem")).toBeVisible();
  await page.locator("#own-input").fill('{"id":"<img src=x>"}');
  await page.locator("#own-left").fill('{"a/b":[true]}');
  await page.locator("#own-right").fill('{"a/b":[1]}');
  await page.getByRole("button", { name: "Compare results" }).click();
  await expect(page.locator("#path")).toContainText("/a~1b/0");
  await expect(page.locator("#inspect img")).toHaveCount(0);
  await page.locator("#decision").selectOption("right");
  const pending = page.waitForEvent("download");
  await page.locator("#test").click();
  const testFile = await readFile(await (await pending).path(), "utf8");
  expect(testFile).toContain('os.environ["CT_ADAPTER"]');
  expect(testFile).not.toContain("<img");
  expect(sent).toEqual([]);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("check imported evidence before replacing the active comparison", async ({
  page,
}) => {
  await page.goto("/compare/index.html");
  const input = path.resolve("../examples/compare/cart-report.json");
  await page.locator("#file").setInputFiles(input);
  await expect(page.locator("#path")).toContainText("/total");
  await expect(page.locator("#cases [aria-pressed=true]")).toHaveText(
    "Reduced input",
  );
  const original = JSON.parse(await readFile(input, "utf8"));
  for (const field of [
    { path: "/total" },
    { guidance: "left" },
    { input: [1] },
    { left: { total: 1.01 } },
  ]) {
    const cases = [
      { ...original.cases[0], ...field },
      ...original.cases.slice(1),
    ];
    await page.locator("#file").setInputFiles({
      name: "bad.json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify({ ...original, cases })),
    });
    await expect(page.locator("#file-status")).toBeVisible();
    await expect(page.locator("#path")).toContainText("/total");
    await page.locator("#example").selectOption("local");
  }
});
