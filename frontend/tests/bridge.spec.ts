import {expect, test} from "@playwright/test";
import {readFile} from "node:fs/promises";

test("one release can reject a generated reply while a second passes", async ({page})=>{
  await page.goto("/rollout?case=bridge");
  const result = page.locator("#plan-headline");
  await expect(result).toHaveText("Upgrade can fail");
  await expect(page.locator("#reply-rows code")).toHaveText(['{"id":1}','{"id":1,"status":"ok"}']);
  const save = page.waitForEvent("download");
  await page.locator("#save-plan").click();
  const fixture = JSON.parse(await readFile(await (await save).path(),"utf8"));
  expect(fixture.old.reply).toEqual({id:1});
  expect(fixture.new.schema.required).toEqual(["id","status"]);
  await page.locator("#bridge-toggle").press("Enter");
  await expect(result).toHaveText("Both accept this reply");
  await expect(page.locator("#reply-rows .good")).toHaveCount(2);
  await page.reload();
  await expect(result).toHaveText("Both accept this reply");
  await page.locator("#change").selectOption("rename");
  await expect(result).toHaveText("Both directions can fail");
  await page.locator("#bridge-toggle").click();
  await expect(page.locator("#reply-rows code").first()).toContainText("job_id");
  await page.locator("#change").selectOption("strict");
  await expect(result).toHaveText("No shared reply exists");
  await expect(page.locator("#bridge-toggle")).toBeHidden();
  await page.locator("#change").selectOption("same");
  await expect(result).toHaveText("The contracts agree");
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});

test("local data never enters a URL, a request or rendered markup",async ({page})=>{
  await page.goto("/rollout?case=bridge");
  await page.locator("#local-lists").click();
  const requests:string[]=[];
  page.on("request",req=>{ if (req.url().startsWith("http")) requests.push(req.url()); });
  function file(contents:string) {
    return {name:"sensitive-name.json",mimeType:"application/json",buffer:Buffer.from(contents)};
  }
  const label = "<img src=x onerror=alert(1)>";
  const field = "secretValue";
  const tool = {
    name: label,
    inputSchema: {type:"object"},
    outputSchema: {type:"object",properties:{[field]:{type:"string",const:label}}}
  };
  const baseline=file(JSON.stringify({tools:[tool]}));
  await page.locator("#old-tools").setInputFiles(baseline);
  await page.locator("#new-tools").setInputFiles(file(JSON.stringify({tools:[{
    ...tool,outputSchema:{...tool.outputSchema,required:[field]}
  }]})));
  await expect(page.locator("#plan-headline")).toHaveText("Upgrade can fail");
  await page.locator("#bridge-toggle").click();
  await expect(page.locator("#reply-rows code").first()).toContainText(label);
  await expect(page.locator("#bridge img")).toHaveCount(0);
  const url = new URL(page.url());
  expect(url.search).toBe("?case=bridge");
  expect(requests).toEqual([]);
  await page.locator("#new-tools").setInputFiles(file('{"tools":[],"tools":[]}'));
  await expect(page.locator("#plan-error")).toContainText("Cannot read");
  await expect(page.locator("#save-plan")).toBeHidden();
  await page.locator("#new-tools").setInputFiles(file(JSON.stringify({tools:[{
    ...tool,outputSchema:{type:"object",anyOf:[{}]}
  }]})));
  await expect(page.locator("#plan-error")).toContainText("Review this tool manually");
  await page.locator("#local-lists").click();
  await expect(page.locator("#plan-headline")).toHaveText("Upgrade can fail");
  await expect(page.getByText(label)).toHaveCount(0);
});
