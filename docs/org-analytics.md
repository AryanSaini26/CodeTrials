# Org adoption analytics

For engineering managers: how is AI-agent adoption going across the org? CodeTrials
computes adoption metrics from the **local** history database — no code uploaded.

```bash
codetrials org                       # summary + per-agent breakdown
codetrials org --json org-metrics.json
codetrials dashboard                  # then open /org
```

## Metrics

- **Evaluations / suite runs** — how much agent work was checked.
- **Trusted / blocked / failed** — outcomes across all evaluations.
- **Policy block rate** — share of evaluations that were blocked.
- **Hidden failure rate** — share that passed public checks but failed hidden ones.
- **Security finding rate** — share with a security-relevant finding.
- **Total cost** and **cost per trusted result**.
- **Per-agent** evaluations, trusted, blocked, and trust rate.

The dashboard `/org` page renders the same metrics, and `codetrials org --json`
exports them for your own BI tooling. Everything is derived from
`.codetrials/history.db`; nothing leaves your machine.
