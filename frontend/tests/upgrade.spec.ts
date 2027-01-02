import { expect, test } from "@playwright/test";

test("distinguish lost tests, runner failures and invalid totals locally", async ({page}) => {
  await page.goto("/upgrade-review/index.html");
  await expect(page.locator("article")).toContainText("2 changed examples");
  const reports = (id: string, name: string, n=1) => page.locator("#"+id).setInputFiles({
    name: id+".xml", mimeType:"application/xml",
    buffer:Buffer.from(`<testsuite tests="${n}"><testcase classname="tests" name="${name}"/></testsuite>`)
  });
  const output = page.locator("#output");
  await reports("old","a");
  await reports("new","b");
  await page.click("#run");
  await expect(output).toContainText("Review this change");
  await expect(output.locator("pre")).toContainText("removed");
  await reports("new","a");
  await page.click("#run");
  await expect(output).toContainText("Clean passes retained");
  await page.selectOption("#runs","no");
  await page.click("#run");
  await expect(output).toContainText("Runner failure");
  await reports("new","a",2);
  await page.click("#run");
  await expect(page.locator("#error")).toContainText("totals differ");
  await expect(output).toBeEmpty();
});
