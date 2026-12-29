import { expect, test, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";
import path from "node:path";

async function save(page: Page, selector: string) {
  const event = page.waitForEvent("download");
  await page.locator(selector).click();
  const file = await event;
  return readFile(await file.path(), "utf8");
}

test("protect JSON when reselecting a trace or changing a control", async ({page}) => {
  await page.goto("/decision-trace");
  await page.locator("#editor summary").click();
  const raw = page.locator("#raw");
  const original = await raw.inputValue();
  await raw.fill('{"unapplied":true}');
  await page.locator("[data-id=approval]").click();
  await expect(page.locator("#draft-dialog")).toBeVisible();
  await page.locator("#draft-keep").click();
  await expect(raw).toHaveValue('{"unapplied":true}');
  await page.locator("#ctrl-choice").selectOption("deny");
  await page.locator("#draft-apply").click();
  await expect(raw).toHaveValue('{"unapplied":true}');
  await expect(page.locator("#edit-status")).toContainText("unchanged");
  await expect(page.locator("#ctrl-choice")).toHaveValue("allow");
  await page.locator("#reset").click();
  await page.locator("#draft-discard").click();
  await expect(raw).toHaveValue(original);
  await raw.fill(original+" ");
  await page.locator("[data-id=resume]").click();
  await page.locator("#draft-apply").click();
  await expect(page.locator("#mode")).toHaveText("Local observations");
});

test("follow one choice to a committed action, with retry, refusal and expiry controls", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/decision-trace");
  const result = page.locator("#result");
  await expect(result).toHaveText("Approval became a cancellation");
  await expect(page.locator("#rows [data-first]")).toHaveCount(1);
  await page.locator("#repair").focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#state")).toHaveText("Passed");
  await page.locator("#ctrl-choice").selectOption("deny");
  await expect(result).toContainText("refusal");
  await page.locator("#ctrl-choice").selectOption("allow");
  for (const [value, title] of [
    ["retry", "One write"],
    ["duplicate", "multiple writes"],
    ["lost", "Evidence is missing"],
  ]) {
    await page.locator("#ctrl-fault").selectOption(value);
    await expect(result).toContainText(title);
  }
  await page.locator("[data-id=clock]").click();
  await expect(result).toContainText("expired");
  await page.locator("#ctrl-route").selectOption("hosted");
  await expect(page.locator("#context")).toContainText(
    "four-minute wait ended",
  );
  await expect(result).toContainText("meet the contract");
  await page.locator("#ctrl-minute").selectOption("30");
  await expect(result).toContainText("expired");
  expect(errors).toEqual([]);
});

test("only enumerate legal orders and distinguish intentional replay from duplicate writes", async ({
  page,
}) => {
  await page.goto("/decision-trace/index.html");
  await page.locator("[data-id=resume]").click();
  await expect(page.locator("#result")).toHaveText("One action ran twice");
  await page.locator("#ctrl-calls").selectOption("3");
  await page.locator("#ctrl-migrate").selectOption("true");
  await expect(page.locator("#ctrl-order option")).toHaveCount(13);
  await page.locator("#ctrl-depends").selectOption("A>B");
  await expect(page.locator("#ctrl-order option")).toHaveCount(5);
  await page.locator("#ctrl-rewind").selectOption("true");
  await expect(page.locator("#result")).toContainText("intentional");
  await page.locator("#ctrl-mode").selectOption("batch");
  await expect(page.locator("#ctrl-order")).toHaveValue("A+B+C");
  for (const id of ["resume", "search", "cleanup", "metrics"]) {
    await page.locator("[data-id=" + id + "]").click();
    await expect(page.locator("#state")).toHaveText("Mismatch");
    await page.locator("#repair").click();
    await expect(page.locator("#state")).toHaveText("Passed");
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  }
});

test("recompute imported evidence privately and export a reviewed oracle, never the failure", async ({
  page,
}) => {
  await page.goto("/decision-trace/index.html");
  await page.locator("#open").click();
  const requests: string[] = [];
  page.on("request", (r) => requests.push(r.url()));
  const file = page.locator("#file");
  await file.setInputFiles(
    path.resolve("../examples/decision-trace/approval.json"),
  );
  await expect(page.locator("#mode")).toHaveText("Local observations");
  const origin = page.locator("#origin-file");
  const summary = {
    schema: "stratum.origin.v1",
    release: "v2",
    attempt: 1,
    verdict: "mismatch",
    matched: 1,
    mismatched: 1,
    unknown: 0,
  };
  const input = (data: object) => ({
    name: "origin.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(data)),
  });
  await origin.setInputFiles(input(summary));
  await expect(page.locator("#state")).toHaveText("Inconclusive");
  await origin.setInputFiles(input({ ...summary, release: "v3" }));
  await expect(page.locator("#origin-status")).toContainText("preserved");
  const exported = JSON.parse(await save(page, "#download"));
  expect(exported.evidence).toEqual(summary);
  await page.locator("#clear").click();
  await expect(page.locator("#state")).toHaveText("Mismatch");
  await page.locator("#review summary").click();
  await expect(page.locator("#pytest")).toBeDisabled();
  await page.locator("#accept").check();
  for (const id of ["pytest", "vitest"]) {
    const content = await save(page, "#" + id);
    expect(content).toContain('"writes":1');
    expect(content).not.toContain("cancel");
    expect(content).not.toContain("mismatch");
  }
  await page.locator("#open").click();
  await file.setInputFiles(input(exported));
  await expect(page.locator("#state")).toHaveText("Inconclusive");
  await expect(page.locator("#pytest")).toBeDisabled();
  await page.locator("#editor summary").click();
  await page.locator("#raw").fill('{"trace":{}, "trace":{}}');
  await page.locator("#apply").click();
  await expect(page.locator("#edit-status")).toContainText("unchanged");
  expect(requests.filter((url) => url.startsWith("http"))).toEqual([]);
});
