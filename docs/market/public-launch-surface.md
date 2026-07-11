# CodeTrials Public Launch Surface

The Public Launch Surface packages existing CodeTrials security, proof, reporting, and Launch Kit
workflows into a buyer-readable local demo path for the AI Coding Agent Security Assessment.

It does not create a new security backend. It reuses local artifacts from the Console, Sensor,
Gateway, ADR, Trust Center, Pilot Runtime, Red Team, proof, and Launch Kit layers, then presents
them as source-free positioning, demo, sample-report, demo-request, and founder-led sales assets.

## Buyer path

1. Read the positioning and landing page.
2. Open the demo microsite.
3. Review the sample report gallery.
4. Inspect the source-free demo-request schema.
5. Enter a category-only founder-led pipeline.
6. Use the sales-call workflow to qualify fit.
7. Convert qualified discovery into a pilot plan.

## Local commands

```bash
codetrials market init
codetrials market positioning generate --out .codetrials/market/latest/positioning.json
codetrials market landing-page generate --out .codetrials/market/latest/landing-page.md
codetrials market demo-site generate --out .codetrials/market/latest/demo-site
codetrials market report-gallery generate --from .codetrials --out .codetrials/market/latest/reports
codetrials market demo-pack --out market-demo/
codetrials market report --out market-report.html
```

## Boundaries

Public launch artifacts are local_demo/sample material. They use categories, buckets, proof states,
hashes, and summaries. They must not publish source code, prompts, implementation logs, diffs,
repository identifiers, private people data, secrets, unsupported customer claims, unsupported
commercial claims, production-adoption claims, testimonials, logos, or certification claims.
