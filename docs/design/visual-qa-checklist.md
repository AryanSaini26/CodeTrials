# CodeTrials v3.2 — Visual QA Checklist

Run after each major page. Mechanizable items are enforced by tests in `frontend/tests/`
(Vitest + Playwright); the rest are manual review against Playwright screenshots at desktop 1440px,
laptop 1280px, tablet 768px, and mobile 390px.

## Clarity

- [ ] Is the hero understandable in 5 seconds?
- [ ] Is the primary CTA obvious?
- [ ] Does the page avoid generic AI SaaS visuals (no purple gradients, no robots)?
- [ ] Does the product preview look real (not lorem-ipsum)?

## Security legibility

- [ ] Are risk states clear (low/medium/high/critical color-coded)?
- [ ] Are proof states clear (valid/invalid/missing)?
- [ ] Is the source-free / privacy boundary visible on every product page?

## Craft

- [ ] Is typography readable; monospace used only for hashes/IDs/commands?
- [ ] Is spacing consistent (shared design tokens)?
- [ ] Is mobile acceptable (fluid to 390px; tables scroll)?
- [ ] Are empty / loading / error states designed?

## Honesty (test-enforced)

- [ ] Is all rendered data source-free (`find_forbidden_keys` == [])?
- [ ] Are all demo/sample labels visible (`local_demo` / `sample`)?
- [ ] Are there zero fake claims (no fake customers, logos, revenue, testimonials, production,
      compliance)?

## Responsiveness breakpoints (manual review of static export)

- [ ] desktop 1440px
- [ ] laptop 1280px
- [ ] tablet 768px
- [ ] mobile 390px

## Test hooks

`frontend/tests/privacy.spec.ts` asserts no forbidden data / fake-claim phrases on any page;
`frontend/tests/routes.spec.ts` asserts each route renders and carries its required markers (CTA,
source-free banner, demo label); `frontend/tests/screenshots.spec.ts` captures the key pages at all
four breakpoints. Component tests live in `frontend/tests/components.test.tsx` (Vitest).
