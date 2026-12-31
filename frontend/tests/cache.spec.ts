import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("FastMCP rollback breaks one retained session and relisting recovers it", async ({page})=>{
  await page.goto("/rollout?case=cache");
  await expect(page.locator("#cache-plan")).toContainText("Refresh before the first call on Bridge");
  await expect(page.locator("#cache-plan")).toContainText("Keep the original list throughout");
  const result = page.locator("#cache-result");
  await expect(result).toHaveText("Reply rejected");
  await expect(page.locator("#cache-matrix .wrong")).toHaveCount(1);
  await expect(page.locator("#cache-matrix .keep")).toHaveCount(8);
  await page.locator("#cache-refresh").press("Enter");
  await expect(result).toHaveText("Reply accepted");
  await expect(page.locator("#cache-schema")).toHaveText("Absent");
  await page.locator("#cache-refresh").press("Enter");
  await expect(result).toHaveText("Reply rejected");
  await page.getByRole("button",{name:"1.10.0 list, Bridge reply, Pass"}).click();
  await expect(result).toHaveText("Reply accepted");
  await expect(page.locator("#cache-reply")).toHaveText('{"result":16}');
  await page.getByRole("button",{name:"Bridge list, 1.9.4 reply, Pass"}).click();
  await expect(page.locator("#cache-reply")).toHaveText("Absent");
  await expect(result).toHaveText("Reply accepted");
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  const download = page.waitForEvent("download");
  await page.locator("#cache-save").click();
  const actual = await readFile(await (await download).path(), "utf8");
  expect(actual).toBe(await readFile("../examples/rollout/cache.json","utf8"));
});

test("a private capture can fail after refresh, with no values disclosed", async ({page})=>{
  await page.goto("/rollout?case=cache");
  await expect(page.locator("#cache-result")).toBeVisible();
  const requests:string[]=[];
  page.on("request",req=>{ if (req.url().startsWith("http")) requests.push(req.url()); });
  const capture = JSON.parse(await readFile("../examples/rollout/cache.json","utf8"));
  delete capture.bridge;
  capture.current.reply.structuredContent = {result:"private-value"};
  const file = page.locator("#cache-file");
  const load = async (text:string)=>file.setInputFiles({
    name:"private.json", mimeType:"application/json", buffer:Buffer.from(text)
  });
  await load(JSON.stringify(capture));
  await expect(page.locator("#cache-count")).toContainText("1 fresh");
  await expect(page.locator("#cache-plan")).toContainText("Fix fresh replies on Current first");
  await page.locator("#cache-refresh").click();
  await expect(page.locator("#cache-why")).toContainText("fresh session fails");
  await expect(page.locator("#cache-save")).toBeHidden();
  expect(await page.locator("body").innerText()).not.toContain("private");
  expect(new URL(page.url()).search).toBe("?case=cache");
  for (const bad of ['{"current":{},"current":{}}', '{"bad":1.25}', 'x'.repeat(65537)]) {
    await load(bad);
    await expect(page.locator("#cache-error")).toContainText("Cannot compare");
    await expect(page.locator("#cache-study")).toBeHidden();
  }
  await page.locator("#cache-reset").click();
  await expect(page.locator("#cache-matrix button")).toHaveCount(9);
  await expect(page.locator("#cache-open")).toBeFocused();
  expect(requests).toEqual([]);
});

test("tool versions stay readable at 200% text size on a narrow phone", async ({page})=>{
  await page.setViewportSize({width:320,height:750});
  await page.goto("/rollout?case=cache");
  await page.addStyleTag({content:":root {font-size:32px !important}"});
  const failure=page.getByRole("button",{name:"1.10.0 list, 1.9.4 reply, Fail"});
  await expect(failure).toBeVisible();
  expect(await failure.evaluate(node=>getComputedStyle(node,"::before").content)).toContain("1.9.4");
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  await failure.press("Enter");
  await expect(page.locator("#cache-result")).toHaveText("Reply rejected");
});
