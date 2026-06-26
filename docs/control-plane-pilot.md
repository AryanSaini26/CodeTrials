# Pilot instrumentation & adoption analytics

## Pilot metrics

Every pilot produces investor-grade evidence from local data.

```bash
codetrials pilot metrics demo
codetrials pilot investor-summary acme --out pilot-investor-summary.md
```

Metrics (agents evaluated, agent PRs, runtime actions intercepted/blocked,
approvals, hidden/security findings, estimated review time saved) come from local
history and runtime sessions. Qualitative fields (feedback, willingness to pay,
conversion) are read from `.codetrials/pilots/<id>/metrics.json` if present. The
**investor summary is anonymized** — no repo names, file paths, or source code,
and zeros are reported honestly.

## Required-check adoption

```bash
codetrials adoption required-checks
codetrials adoption report --anonymized
```

Shows repos with the required check, PRs/agent-PRs checked, blocks, approvals,
average check duration, and failure/block rates — also on the
`/control-plane/adoption` dashboard page. The report can be anonymized for the
funding proof pack.
