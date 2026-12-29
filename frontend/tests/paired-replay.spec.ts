import { expect, test, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";

async function saved(page: Page, id: string) {
  const next = page.waitForEvent("download");
  await page.locator(id).click();
  const download = await next;
  return readFile(await download.path(), "utf-8");
}

test("read both partial results and export the measured Go regression", async ({ page }) => {
  await page.goto("/pair");
  const requests: string[] = [];
  page.on("request", req => { if (req.url().startsWith("http")) requests.push(req.url()); });
  const finding = page.locator("#finding");
  await expect(finding).toContainText("#105 lost weight");
  await expect(page.locator("#results tr").nth(1).locator("td")).toHaveText(["3.5","0.5","0.5"]);
  await expect(page.locator("#totals strong")).toHaveText(["2 / 12","6 / 12","4 / 12","12 / 12"]);
  await page.getByRole("button", {name:"Inspect #106 only"}).click();
  await expect(finding).toContainText("failed at decoding");
  await expect(page.locator("#decode")).toContainText("unknown encoding flag");
  await page.getByRole("button", {name:"Inspect Both patches"}).click();
  await expect(page.locator("#buckets tr").last().locator("td")).toHaveText(["1","0.5","2"]);
  await page.locator("#scale button").nth(1).click();
  await expect(page.locator("#buckets tr").last().locator("td")).toHaveText(["0","3.5","0"]);
  await page.locator("#weight button").last().click();
  await expect(finding).toContainText("6.1416");
  const note = await saved(page,"#note");
  expect(note).toContain("Scale 0, zero weight 3.141592653589793");
  expect(note).toContain("be6500702aafdc91b14ec1477335dafbb4032b03");
  expect(await saved(page,"#test")).toBe(await readFile("../examples/pair/weighted_test.go","utf-8"));
  expect(requests).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("carry only the selected public revision through the redirect", async ({page}) => {
  await page.goto("/pair?build=both&secret=discard");
  await expect(page.locator("#finding")).toContainText("Both patches kept all 3.5");
  expect(page.url()).not.toContain("secret");
  await page.goto("/pair?build=not-a-revision");
  await expect(page.locator("#finding")).toContainText("#105 lost weight");
});

test("preserve the actual input after focus moves and on reload", async ({page}) => {
  await page.emulateMedia({forcedColors:"active", reducedMotion:"reduce"});
  await page.goto("/pair?build=both&weight=pi&scale=-2");
  await expect(page.locator("#batch")).toContainText("7 becomes −14");
  await expect(page.locator("#buckets tr").first().locator("td")).toHaveText(["1","3.1416","2"]);
  for (const scale of ["1","2"]) {
    const selected = page.locator("#scale").getByRole("button",{name:scale,exact:true});
    await selected.click();
    await page.locator("#weight button").first().click();
    await expect(selected).toHaveCSS("border-top-style","double");
    await expect(page.locator("#batch")).toContainText("Scale "+scale+".");
    await page.reload();
    await expect(selected).toHaveAttribute("aria-pressed","true");
    await expect(page.locator("#finding")).toContainText("Both patches kept all 3.5");
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  }
});
