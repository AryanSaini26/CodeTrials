# Billing & plans (beta packaging)

Plan and entitlement definitions so the product is ready to charge later. **No
billing is enforced** — these are advisory, and there is no Stripe integration
yet.

```bash
codetrials billing plans     # list plans and limits
codetrials billing status    # show the current plan (default: free)
codetrials billing check     # this month's usage vs the plan's limits
```

## Plans

| Plan | Reports/mo | Projects | Users | Cloud | GitHub App |
|---|---|---|---|---|---|
| free | 5 | 1 | 1 | yes | - |
| private-report | 20 | 3 | 5 | yes | - |
| team-beta | 100 | 10 | 10 | yes | yes |
| self-hosted-beta | unlimited | unlimited | unlimited | yes | yes |
| enterprise | unlimited | unlimited | unlimited | yes | yes |

The current plan lives in `.codetrials/billing.json` (defaults to `free`).
`billing check` compares this month's metered usage (see
[usage metering](usage-metering.md)) against the plan's limits and reports
within/over — but never blocks. Pricing hypotheses are in [pricing](pricing.md).
