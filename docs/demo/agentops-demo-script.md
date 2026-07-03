# AgentOps Demo Script

A local-first, fully offline demo of the AgentOps Control Plane.

## Story

1. CodeTrials mines tasks from a repository and classifies them (docs, bugfixes, tests, auth, CI,
   dependency updates, unknown work).
2. It benchmarks fixture agents across repeated attempts and builds a repo-specific trust model.
3. A new backend bugfix issue arrives; AgentOps routes it to the best agent with a fallback and
   guardrails.
4. Shadow mode shows what CodeTrials would have chosen versus what the team actually used.
5. A risky agent trace starts touching CI and weakening tests; the early-warning monitor pauses the
   run.
6. AgentOps recommends switching agent or handing off to a human, and produces a verifiable proof.

## Commands

```bash
codetrials agentops init
codetrials agentops tasks mine --from-github-fixture fixtures/agentops/github-history.json
codetrials agentops tasks classify
codetrials agentops agents register fixture-good
codetrials agentops agents register fixture-risky
codetrials agentops benchmark create --agents fixture-good,fixture-risky --attempts 3
codetrials agentops benchmark run
codetrials agentops benchmark normalize
codetrials agentops trust build
codetrials agentops routing-policy compile
codetrials agentops route --issue fixtures/agentops/issues/backend-validation-bug.json
codetrials agentops shadow --from-pr-fixture fixtures/agentops/prs/claude-backend-bugfix.json
codetrials agentops traces ingest --from-fixture \
  fixtures/agentops/sessions/risky-ci-touch-session.json
codetrials agentops monitor features latest
codetrials agentops monitor evaluate latest --mode enforce
codetrials agentops intervention latest
codetrials agentops proof latest --out agentops-proof.json
codetrials agentops proof verify agentops-proof.json
codetrials agentops report latest --out agentops-report.html
```

Or generate the whole thing at once:

```bash
codetrials agentops demo-pack --scenario trust-router-early-warning --out agentops-demo/
```

## Honesty

Demo data is fixture and synthetic. No production, customer, or revenue metrics are shown. AgentOps
recommends and packages; it does not auto-run agents, auto-merge PRs, or auto-roll back production.
