# Product demos & quickstart

Get from zero to "I see the value" in minutes, with no API keys.

```bash
codetrials quickstart                       # guided first-run walkthrough
codetrials demo run --scenario risky-pr     # evaluate a risky agent PR
codetrials demo open                         # open the HTML report
codetrials demo reset                        # clear demo output
```

## Scenarios

| Scenario | Shows |
|---|---|
| `risky-pr` | Independent diff scan blocks a SQL-injection PR |
| `hidden-test-fail` | A hidden security probe catches what public tests missed |
| `ci-weakening` | Routing flags an agent quietly weakening CI |
| `slack-injection` | Team-agent context risk scanning on a Slack thread |
| `agent-comparison` | Two agents compared on one task; safer one recommended |

Each demo runs the same independent-verification path the product uses on real
PRs, then writes `.codetrials/demos/<scenario>/report.html`. Nothing leaves your
machine and no agent keys are required. See
[`examples/product-demos/`](../examples/product-demos/).
