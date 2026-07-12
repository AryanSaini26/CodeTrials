import { test } from "@playwright/test";

// Capture the key pages at the active breakpoint (project viewport) for manual visual QA against
// docs/design/visual-qa-checklist.md. Screenshots land in test-results/ (gitignored).
const KEY_PAGES: { route: string; name: string }[] = [
  { route: "/", name: "landing" },
  { route: "/demo", name: "demo" },
  { route: "/console", name: "console" },
  { route: "/console/sessions", name: "console-sessions" },
  { route: "/console/incidents", name: "console-incidents" },
  { route: "/console/trust", name: "console-trust" },
  { route: "/console/evidence", name: "console-evidence" },
  { route: "/reports", name: "reports" },
  { route: "/proof", name: "proof" },
  { route: "/docs/start-here", name: "docs-start-here" },
];

for (const { route, name } of KEY_PAGES) {
  test(`screenshot ${name}`, async ({ page }, testInfo) => {
    await page.goto(route);
    await page.waitForLoadState("networkidle");
    await page.screenshot({
      path: testInfo.outputPath(`${name}-${testInfo.project.name}.png`),
      fullPage: true,
    });
  });
}
