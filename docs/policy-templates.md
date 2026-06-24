# Enterprise policy templates

Ready-made policies for different risk levels, so teams don't start from a blank
file.

```bash
codetrials policy template list
codetrials policy template install fintech --out codetrials.policy.yaml
```

## Templates

| Template | Mode | For |
|---|---|---|
| `permissive` | warn | Low-risk experimentation; blocks only secret leaks |
| `startup-standard` | warn | Sensible defaults for a fast-moving team |
| `security-sensitive` | block | Strict blocking for sensitive codebases |
| `fintech` | block | Financial services (tight approval gates) |
| `healthcare` | block | Healthcare / PHI codebases |
| `open-source-maintainer` | warn | Accepting agent contributions to OSS |

## Trade-offs

- **warn** mode surfaces decisions but never fails the command — good for
  rollout and observation.
- **block** mode fails when a blocking finding occurs — use once you trust the
  signal and want a hard gate.

`block_on` lists findings that block; `require_approval_on` lists findings that
need a human sign-off; `max_risk_score` caps the allowed aggregate risk. Every
template is validated in CI. PR comments show which template/policy was applied.

The files live in [`policies/`](../policies/) and stay in sync with the module.
