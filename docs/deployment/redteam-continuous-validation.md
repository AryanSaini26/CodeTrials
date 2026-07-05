# Continuous red-team validation (v2.4)

CodeTrials does not run schedules in the background. `redteam schedule create` produces a schedule
config and a GitHub Actions workflow template that your CI runs on a cadence (daily/weekly/monthly).

```bash
codetrials redteam schedule create --suite redteam-suite.json --cadence daily \
  --out redteam-schedule.json --workflow-out .github/workflows/codetrials-redteam.yml
codetrials redteam schedule next redteam-schedule.json --out next-run-plan.json
```

The workflow runs the suite in fixture mode, evaluates, scores, and verifies a signed proof, then
uploads the red-team artifacts. This gives continuous validation without any hosted service.
