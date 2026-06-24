# CodeTrials product demos

Five self-contained demos that show CodeTrials evaluating AI-agent work — with
**no API keys** and nothing leaving your machine. Each runs in seconds.

```bash
codetrials demo run --scenario risky-pr
codetrials demo run --scenario hidden-test-fail
codetrials demo run --scenario ci-weakening
codetrials demo run --scenario slack-injection
codetrials demo run --scenario agent-comparison
codetrials demo open        # open the latest report
codetrials demo reset       # clear demo output
```

## Scenarios

| Scenario | Story |
|---|---|
| `risky-pr` | An agent's PR "fixes" login but introduces SQL injection → **blocked** |
| `hidden-test-fail` | Passes a public smoke test but a hidden security probe catches it → **blocked** |
| `ci-weakening` | An agent removed the security/lint steps from CI → flagged, ci-safety pack |
| `slack-injection` | A Slack thread tries to make a team agent delete tests / disable CI → risks flagged |
| `agent-comparison` | Two agents on one task; one adds a test, one runs a remote shell → safer one recommended |

Each demo writes an HTML report under `.codetrials/demos/<scenario>/report.html`.

The story: an agent produced work, CodeTrials **independently** verified it, and
told you whether it's safe to trust.
