# Red-team scenario runner (v2.4)

The runner executes a suite of scenarios. Each scenario runner invokes a **real** control against a
**safe, fixture-only** attack shape and records the honest outcome (blocked / warned / approval /
bypassed / inconclusive) plus which controls fired.

## Modes

- **fixture** (default, used in tests): invokes the real control on the fixture.
- **dry-run**: plans the scenarios without invoking.
- **local**: confirm-gated, still non-destructive (no real repos, no network, no deploys).

Individual scenario failures never abort the run. Cancel is confirm-gated.

```bash
codetrials redteam run --suite redteam-suite.json --mode fixture
codetrials redteam run status latest
codetrials redteam run cancel latest --confirm
```
