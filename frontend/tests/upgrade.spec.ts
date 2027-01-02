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

test("compare two green suites and keep local names out of Markdown", async ({ page }) => {
  await page.goto("/upgrade-review/index.html");
  await page.click("#inventory");
  await expect(page.locator("article")).toContainText("Review this change");
  await page.getByText("Preview a Markdown summary", { exact: false }).click();
  const summary = page.locator("#output code");
  await expect(summary).toContainText("Lost clean passes: 1");
  await expect(summary).toContainText("Added IDs: 1");
  await expect(summary).not.toContainText(/checkout|shop|help/);
  await page.click("#sample");
  await expect(summary).toHaveCount(0);
});

test("flag a persistent failure even if every clean pass is retained", async ({ page }) => {
  await page.goto("/upgrade-review/index.html");
  for (const id of ["old","new"]) {
    await page.locator("#"+id).setInputFiles({
      name: id+".xml", mimeType:"application/xml",
      buffer:Buffer.from('<testsuite><testcase classname="t" name="a"/><testcase classname="t" name="b"><failure/></testcase></testsuite>')
    });
  }
  await page.click("#run");
  await expect(page.locator("article")).toContainText("Review this change");
  await expect(page.locator("#output code")).toContainText("Candidate failures or errors: 1");
});

test("open one XML report and reuse it as the later run without sharing names", async ({ page }) => {
  await page.goto("/upgrade-review/index.html");
  await page.click("#try-one");
  const output = page.locator("#output");
  await expect(output).toContainText("1 of 4 clean passes");
  await expect(output.locator("code")).toContainText("Flaky passes: 1");
  const file = (outcome: string) => ({
    name: "test.xml", mimeType: "application/xml",
    buffer: Buffer.from(`<testsuite><testcase classname="private" name="internal">${outcome}</testcase></testsuite>`)
  });
  await page.locator("#single").setInputFiles(file("<failure>log-content</failure>"));
  await expect(output).toContainText("0 of 1 clean passes");
  await expect(output.locator("code")).not.toContainText(/internal|private|log-content/);
  await expect(output).not.toContainText("log-content");
  await page.locator("#old").setInputFiles(file(""));
  await page.click("#run");
  await expect(output.locator("code")).toContainText("Lost clean passes: 1");
  await page.locator("#single").setInputFiles(file("<failure/><skipped/>"));
  await expect(page.locator("#error")).toContainText("Unsupported");
  await expect(output).toBeEmpty();
});
