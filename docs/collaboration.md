# Team collaboration

CodeTrials is useful for a team, not just one developer. Findings can be
assigned, discussed, and have their risk formally accepted, and policy
exceptions can be time-boxed.

```bash
codetrials findings assign run1:secret_detected --to alice@example.com
codetrials findings comment run1:secret_detected --body "checked, false positive"
codetrials findings accept-risk run1:secret_detected --reason "lead approved" --expires 2026-12-31
codetrials findings list
codetrials exceptions add ci_workflow_change --reason "known migration" --expires 2026-12-31
codetrials exceptions list
```

A finding id is any stable reference you choose (for example
`<run_id>:<category>`).

## Accepted risk and exceptions

Risk acceptance **requires a reason and an expiry** — there is no permanent
sign-off. Accepted risks and policy exceptions show as active or expired, appear
on the `/org` dashboard, and are included in the compliance audit export
(`codetrials audit export`).
