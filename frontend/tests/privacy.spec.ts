import { expect, test } from "@playwright/test";
import { ROUTES } from "./route-list";

// Forbidden source-free substrings and fake-claim phrases must never appear in rendered text.
const FORBIDDEN = ["-----begin", "secret_value", "password:", "aws_secret", "ghp_", "sk-live"];
const FAKE_CLAIMS = [
  "trusted by",
  "fortune 500",
  "our customers",
  "customers trust",
  "increased revenue",
  "millions in revenue",
  "soc 2 certified",
  "iso certified",
  "guaranteed compliance",
  "testimonial",
  "in production at",
];

test.describe("source-free + no fake claims on every route", () => {
  for (const route of ROUTES) {
    test(`${route} is clean`, async ({ page }) => {
      await page.goto(route);
      const text = ((await page.locator("body").innerText()) || "").toLowerCase();
      for (const bad of FORBIDDEN) {
        expect(text, `${route} contains forbidden ${bad}`).not.toContain(bad);
      }
      for (const claim of FAKE_CLAIMS) {
        expect(text, `${route} contains fake claim ${claim}`).not.toContain(claim);
      }
    });
  }
});

test("product pages carry a source-free / demo label", async ({ page }) => {
  for (const route of [
    "/demo",
    "/change",
    "/change/evidence",
    "/change/proof",
    "/change/demo",
    "/console",
    "/reports",
    "/proof",
    "/live",
    "/live/github",
    "/live/webhooks",
    "/live/ci",
    "/live/runs",
    "/live/readiness",
  ]) {
    await page.goto(route);
    const text = ((await page.locator("body").innerText()) || "").toLowerCase();
    expect(text, route).toContain("local_demo");
    expect(text, route).toContain("source-free");
  }
});
