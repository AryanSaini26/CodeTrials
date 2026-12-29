import { test, expect, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";

async function download(page: Page, id: string) {
  const next = page.waitForEvent("download");
  await page.locator(id).click();
  const output = await next;
  return readFile(await output.path(), "utf8");
}

test("switch versions above the fold, inspect −5 and keep just this registry", async ({page}) => {
  for (const width of [320,390]) {
    await page.setViewportSize({width,height:740});
    await page.goto("/rules?registry=filtered&version=first");
    await expect(page.locator("#summary")).toContainText("hides the mismatch");
    await page.locator("#probe").selectOption("mixed");
    await expect(page.locator("#counts")).toHaveText("4 counted · 2 expected · 2 extra");
    await expect(page.locator("#observations")).toBeHidden();
    const revised = page.getByRole("button",{name:"Revised"});
    await expect(revised).toBeInViewport({ratio:1});
    await revised.click();
    await expect(page.locator("#counts")).toHaveText("2 counted · 2 expected · 0 extra");
    await expect(page.locator("#summary")).toBeInViewport({ratio:1});
    expect(await page.evaluate(()=>window.scrollY)).toBe(0);
    await page.getByRole("button",{name:"First attempt"}).click();
    await page.locator("#inspect").click();
    await expect(page.locator("#event")).toContainText("-5");
    await expect(page.getByRole("button",{name:"Inspect value -5"})).toBeFocused();
    await page.locator("#expand").click();
    await expect(page.locator("#observations")).toBeVisible();
    await page.locator("#export").click();
    await page.locator("#confirm").check();
    const script = await download(page, "#download");
    expect(script).toContain("mixed");
    expect(script).not.toContain("filtered");
  }
});

test("an accepted rule distinguishes behavior, evidence and an exception", async ({page}) => {
  const errors: string[] = [];
  page.on("pageerror", err => errors.push(err.message));
  await page.goto("/rules");
  const title = page.locator("#summary");
  await expect(title).toHaveText("The timer counts 2 extra events");
  await expect(page.locator(".wrong")).toHaveCount(2);
  await page.locator("#probe").selectOption("default");
  await expect(title).toContainText("hides the mismatch");
  await page.locator("#rows [data-id=mixed]").click();
  await page.getByRole("button",{name:"Revised"}).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("#totals")).toContainText("Matches · 5");
  await expect(page.getByRole("button",{name:"Revised"})).toBeFocused();
  await page.locator("#example").selectOption("time");
  await expect(page.locator("#rows .behavior_gap")).toHaveCount(4);
  await page.locator("#example").selectOption("limit");
  await expect(page.locator("#rows .test_gap")).toHaveCount(4);
  await page.getByRole("button",{name:"More tests"}).click();
  await expect(page.locator("#rows .verified")).toHaveCount(6);
  await page.locator("#example").selectOption("lease");
  await expect(page.locator("#rows .exception")).toHaveCount(2);
  await page.locator("#export").click();
  await expect(page.locator("#download")).toBeDisabled();
  await page.locator("#confirm").check();
  const script = await download(page, "#download");
  expect(script).toContain("gauges");
  expect(script).not.toContain("cumulative");
  expect(script).not.toContain("timing");
  await page.locator("#example").selectOption("chat");
  await expect(page.locator("#rows .behavior_gap")).toHaveCount(4);
  await page.getByRole("button", {name:"Repaired"}).click();
  await expect(page.locator("#rows .verified")).toHaveCount(12);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(errors).toEqual([]);
});

test("imports preserve a draft, reject invalid evidence and stay on device", async ({page}) => {
  await page.goto("/rules/index.html");
  const requests: string[] = [];
  page.on("request", req => { if (req.url().startsWith("http")) requests.push(req.url()); });
  const raw = await download(page, "#save");
  const data = JSON.parse(raw);
  const select = async (s: string) => page.locator("#upload").setInputFiles({
    name:"report.json",mimeType:"application/json",buffer:Buffer.from(s)
  });
  await select(raw.replace('"version":','"version":"bad","version":'));
  await expect(page.locator("#message")).toContainText("only once");
  await select(" ".repeat(65537));
  await expect(page.locator("#message")).toContainText("too large");
  data.rule.reviewer=null;
  data.rule.expectation="<input id='injected'>";
  await select(JSON.stringify(data));
  await expect(page.locator("#expectation")).toHaveText(data.rule.expectation);
  await expect(page.locator("#injected")).toHaveCount(0);
  await expect(page.locator("#export")).toBeDisabled();
  await page.locator("#edit").click();
  await page.locator("#json").fill('{"bad":true}');
  await page.locator("#apply").click();
  await expect(page.locator("#error")).toBeVisible();
  await expect(page.locator("#json")).toHaveValue('{"bad":true}');
  await page.keyboard.press("Escape");
  await expect(page.locator("#edit")).toBeFocused();
  await select(raw);
  await expect(page.locator("#rows .behavior_gap")).toHaveCount(2);
  await expect(page.locator("#export")).toBeEnabled();
  expect(requests).toEqual([]);
});
