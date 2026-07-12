import { expect, test } from "@playwright/test";
import { ROUTES } from "./route-list";

test.describe("routes load", () => {
  for (const route of ROUTES) {
    test(`GET ${route} renders`, async ({ page }) => {
      const response = await page.goto(route);
      expect(response?.status(), route).toBeLessThan(400);
      // The brand is present on every page (header or footer).
      await expect(page.getByText("CodeTrials").first()).toBeVisible();
      // No client-side error overlay.
      await expect(page.locator("text=Application error")).toHaveCount(0);
    });
  }
});

test("landing hero is obvious and has both CTAs", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: /Security and trust evidence for AI coding agents/i }),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: /Request assessment call/i }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: /View interactive demo/i })).toBeVisible();
});

test("demo has an interactive timeline that changes on click", async ({ page }) => {
  await page.goto("/demo");
  await page.getByRole("button", { name: /Privacy engine rejects/i }).click();
  await expect(page.getByText(/reason code: SENSOR_EVENT_REJECTED_PRIVACY/i)).toBeVisible();
});

test("proof viewer shows tamper failure", async ({ page }) => {
  await page.goto("/proof");
  await page.getByRole("button", { name: /tampered/i }).click();
  await expect(page.getByText(/verification failed/i)).toBeVisible();
});
