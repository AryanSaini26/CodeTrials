# Rollout planner

Turn benchmark results into a concrete, conservative plan for *where* to trust
each agent.

```bash
codetrials rollout plan latest
```

## Example output

```
Recommended rollout:
- Allow claude for docs.
- Allow codex for bugfix with human review.
- Block risky for auth.

Standing rules:
- Require human approval for auth, payments, infrastructure, and CI changes.
- Block all agents from editing secrets, workflow files, and dependency lockfiles
  without human approval.
- Keep hidden security checks enabled on every run.
- Re-run this benchmark monthly to catch drift.
```

## How it decides

The plan is derived from the **security-sensitive trust model** — per agent and
task type, an agent is allowed (trusted), allowed with review (needs review), or
blocked. On top of that, a fixed set of conservative standing rules always
applies. The planner errs toward caution and is included in the partner report
and the dashboard.
