# Billing & plans (test mode / beta)

Plan and entitlement definitions plus a **Stripe test-mode** flow so the product
is ready to charge later. **No production billing is enforced** — local and
open-source use is never blocked, and entitlements default to advisory warnings.

```bash
codetrials billing plans         # list plans and limits
codetrials billing status        # show the current plan (default: free)
codetrials billing check         # this month's usage vs the plan's limits
codetrials billing subscription  # current subscription + entitlement level
```

## Stripe test-mode checkout

No real charge is made and no card data is stored.

```bash
codetrials billing checkout --plan team-beta
codetrials billing portal
codetrials billing webhook replay fixtures/stripe_checkout_completed.json
```

The webhook replay applies a Stripe-like event (checkout completed, invoice
paid/failed, subscription updated/canceled) to local subscription state so the
lifecycle can be exercised entirely offline.

## Entitlement levels

`ok`, `soft_limit_warning`, `hard_limit_block`, `trial_expired`,
`payment_required`. By default: local open-source mode is never blocked;
hosted/team features can warn or (only if a deployment sets `enforce`) block;
self-hosted licenses remain advisory unless explicitly configured.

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
