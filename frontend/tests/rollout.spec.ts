import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("move the refresh, replay the reply and keep the measured trace", async ({page}) => {
  await page.goto("/rollout?shape=obscure&extra=removed");
  const outcome = page.locator("#outcome");
  await expect(outcome).toContainText("Reply rejected");
  expect(page.url()).not.toContain("removed");
  await expect(page.locator("#count")).toContainText("0 of 10");
  await expect(page.locator("#steps .refresh")).toContainText("id, status");
  const download=page.waitForEvent("download");
  await page.locator("#save").click();
  const traces = JSON.parse(await readFile(await (await download).path(),"utf-8"));
  expect(traces.observations).toHaveLength(2);
  expect(traces.observations[0].trace).toEqual(["tools/list=stable","queued=stable","list_changed received","tools/list=required","return=stable"]);
  const requests:string[] = [];
  page.on("request",req=>{ if (req.url().startsWith("http")) requests.push(req.url()); });
  await page.getByRole("button",{name:"After reply"}).click();
  await expect(outcome).toContainText("Reply accepted");
  await expect(page.locator("#expects")).toHaveText("id");
  await expect(page.locator("#steps li").last()).toHaveClass("refresh");
  await page.locator("#shape").selectOption("rename");
  await page.getByRole("button",{name:"Before call"}).click();
  await expect(page.locator("#reply")).toContainText("job_id");
  await page.getByRole("button",{name:"During call"}).click();
  await expect(outcome).toContainText("Reply rejected");
  await page.locator("#shape").selectOption("optional");
  await expect(page.locator("#count")).toContainText("10 of 10");
  expect(requests).toEqual([]);
  await page.reload();
  await expect(page.locator("#shape")).toHaveValue("optional");
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});

test("compare a missing earlier test and the revert", async ({page})=>{
  await page.goto("/rollout?case=preserve");
  await expect(page.locator("#observed")).toContainText("StopIteration");
  await expect(page.locator("#merged")).toHaveText("18 / 18");
  await expect(page.locator("#older")).toHaveText("18 / 19");
  await page.getByRole("button",{name:"#1408"}).click();
  await expect(page.locator("#older")).toHaveText("19 / 19");
  await page.getByRole("button",{name:"#1420"}).click();
  await page.reload();
  await expect(page.locator("#observed")).toContainText("returned 18");
  await expect(page.locator("#merged")).toHaveText("17 / 18");
  const download=page.waitForEvent("download");
  await page.locator("#download").click();
  const source=await readFile(await (await download).path(),"utf-8");
  expect(source).toContain("assert next(items) == 18");
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  await page.locator("#case").selectOption("tool");
  await expect(page.locator("#outcome")).toBeVisible();
});

test("check both directions, preserve the selection and download a CLI fixture", async ({page}) => {
  await page.goto("/rollout?case=direction&start=omitted&end=required");
  const result = page.locator("#direction-outcome");
  await expect(result).toContainText("Only upgrade fails");
  await expect(page.locator("#pairs button")).toHaveCount(42);
  await expect(page.locator("#pairs .wrong")).toHaveCount(23);
  await page.locator("#swap").click();
  await expect(result).toContainText("Only rollback fails");
  await page.reload();
  await expect(result).toContainText("Only rollback fails");
  await page.getByRole("button", {name:"Optional, sent to Required status, accepted", exact:true}).click();
  await expect(result).toContainText("Both replies accepted");
  await page.locator("#start").selectOption("omitted");
  await expect(result).toContainText("Only upgrade fails");
  const output=page.waitForEvent("download");
  await page.locator("#save-fixture").click();
  const sample=JSON.parse(await readFile(await (await output).path(),"utf-8"));
  expect(sample.old.reply).toEqual({id:41});
  expect(sample.new.schema.required).toEqual(["id","status"]);
  await page.locator("#end").selectOption("omitted");
  expect(await page.locator("#start").inputValue()).not.toBe(await page.locator("#end").inputValue());
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});

test("keep the changed result visible in landscape",async ({page})=>{
  await page.setViewportSize({width:667,height:375});
  await page.goto("/rollout");
  await page.getByRole("button",{name:"After reply"}).press("Enter");
  await expect(page.locator("#outcome")).toContainText("Reply accepted");
  await expect(page.locator("#reason")).toBeInViewport({ratio:1});
  await expect(page.locator("#overall")).toContainText("0 of 40");
});
