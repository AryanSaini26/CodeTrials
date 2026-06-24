# Advanced dashboard pages

The local dashboard (`codetrials dashboard`) now surfaces the deeper analyses
alongside the run history.

```bash
codetrials dashboard            # http://127.0.0.1:8765
```

## Suite page

Each suite run links to two new pages and shows the **decomposed trust
dimensions** (correctness / reliability / safety / overall trust score) instead
of a single opaque verdict.

## Cost & ROI page — `/runs/{id}/cost`

Total spend and coverage, a per-agent cost breakdown, and the ROI table
(cost-per-pass, passes-per-dollar) with the best-value agent highlighted. Shows a
notice when no cost data is available.

## Regression page — `/runs/{id}/regression`

Automatically compares the suite run against the **previous run of the same
named suite** and lists every changed agent×task case — regressions highlighted —
with pass-rate and score deltas. Shows a notice when there is no earlier run to
compare against.

All pages are read-only projections of local history; nothing is sent anywhere.
