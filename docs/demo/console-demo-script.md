# Console demo script

```bash
uv run codetrials console init
uv run codetrials console config init --out .codetrials/console/latest/console-config.yaml
uv run codetrials console build-state --from .codetrials --out .codetrials/console/latest/console-state.json
uv run codetrials console validate-state .codetrials/console/latest/console-state.json
uv run codetrials console proofs verify-linked --out .codetrials/console/latest/linked-proof-verification.json
uv run codetrials console demo-state --scenario github-mcp-ci-agent-trace --out .codetrials/console/latest/demo-state.json
uv run codetrials console health --out .codetrials/console/latest/console-health.json
uv run codetrials console report --out console-report.html
uv run codetrials console export-demo --out codetrials-console-demo/
uv run codetrials v2.9 readiness
```

Then open the routes: `/app/console`, `/app/console/setup`, `/app/console/sessions`,
`/app/console/incidents`, `/app/console/trust`, `/app/console/evidence`, `/app/console/reports`,
`/app/console/readiness`. All data is local demo — not production, customer, or real telemetry.
