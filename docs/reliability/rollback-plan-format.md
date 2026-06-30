# Rollback Plan Format

A rollback plan is a **plan**, not an action. CodeTrials never executes a rollback
automatically; actual mutation always requires explicit operator confirmation.

## Schema (`rollback_plan_id` = `ctrollback_…`)

| Field | Meaning |
| --- | --- |
| `rollback_plan_id` | `ctrollback_` + truncated hash. |
| `release_candidate_id` | Candidate the plan applies to. |
| `trigger_reason_codes` | Outcome reason codes that justify a rollback. |
| `rollback_type` | `revert_pr` / `redeploy_previous` / `disable_feature_flag` / `manual`. |
| `requires_confirmation` | Always `true`. |
| `steps` | Ordered, category-level steps (no raw commands against production). |
| `evidence_hashes` | Hashes linking back to the release candidate. |
| `limitations` | Explicit note that CodeTrials never auto-executes a rollback. |

## Type selection

- A feature flag is present → `disable_feature_flag`.
- Otherwise rollback is available → `revert_pr`.
- Otherwise → `manual` (engage the service owner).

## Commands

```bash
codetrials release-assurance rollback-plan latest --out rollback-plan.json
codetrials release-assurance rollback-plan-explain rollback-plan.json
codetrials release-assurance rollback-plan-validate rollback-plan.json
```

The gate treats a missing rollback plan as `ROLLBACK_PLAN_MISSING` only when a rollback is
required *and* not otherwise available.
