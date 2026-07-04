# Rollout Intelligence demo script

A 10-minute walkthrough of AgentOps Rollout Intelligence over safe, local fixtures.

## Setup

```bash
uv sync --all-groups
codetrials rollout init
codetrials rollout collect-pr-history --from-fixture fixtures/rollout/pr-history.json
codetrials rollout collect-release-history --from-fixture fixtures/rollout/release-history.json
codetrials rollout collect-incident-history --from-fixture fixtures/rollout/incident-history.json
codetrials rollout collect --from-agentops .codetrials/agentops/
```

## Story

1. **Census** — `codetrials rollout census build`: how many agents/repos are active, and how much
   activity is unknown.
2. **Adoption / retention** — `codetrials rollout adoption` and `codetrials rollout retention`:
   who keeps using agents versus one-time experiments (aggregate cohorts, no individual ranking).
3. **Cost / value / review burden** — `codetrials rollout cost`, `... value`, `... review-burden`:
   bucketed cost estimates and labeled value proxies.
4. **Risk / compliance / gaps** — `codetrials rollout risk`, `... policy-compliance`,
   `... governance-gaps`: sensitive-task exposure, bypass events, missing controls.
5. **Portfolio** — `codetrials rollout portfolio recommend`: expand / restrict / keep-limited /
   pause per agent-task pair.
6. **Simulate** — `codetrials rollout simulate --expand-agent claude-code --team backend`.
7. **Recommend + delegation** — `codetrials rollout recommend` and
   `codetrials rollout delegation-matrix`.
8. **Proof + report** — `codetrials rollout proof latest`, `codetrials rollout proof verify ...`,
   `codetrials rollout report --out rollout-report.html`,
   `codetrials rollout executive-summary --out executive-summary.md`.
9. **Policy update** — `codetrials rollout policy-update` then `... policy-update-apply --dry-run`.

## Talking points

Local-first, aggregate-only, no individual ranking, honest limitations, and a signed, verifiable
rollout proof. A one-command demo pack is available: `codetrials rollout demo-pack`.
