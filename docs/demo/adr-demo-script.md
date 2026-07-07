# ADR demo script

A deterministic, local walkthrough of Agent Detection & Response. All data is fixture/local; no
external services and no real mutation.

## Setup

```bash
uv sync --all-groups
uv run codetrials adr init --out .codetrials/adr/latest
```

## Story

A security/platform team wants visibility into AI coding-agent activity. CodeTrials ADR:

1. Ingests Gateway, Enterprise, Red Team, Skillchain, WorkGraph, AgentOps, GitHub, MCP, CI, and
   secrets fixture telemetry.
2. Builds normalized agent sessions.
3. Detects one risky Claude Code session that calls an unsigned MCP tool, attempts a secret-like
   data flow to a network-capable tool, and edits CI outside its WorkGraph scope.
4. Correlates the evidence into one incident (the Gateway blocked the data flow; Skillchain shows an
   untrusted package; Red Team history shows prior-attack similarity).
5. Builds a session timeline and recommends revoking the credential lease, quarantining the MCP
   tool, suspending the agent session, and adding a policy rule.
6. On confirmation (fixture mode), generates signed incident evidence, SOC-ready alerts, and a
   buyer-ready report.

## Commands

```bash
uv run codetrials adr ingest all
uv run codetrials adr sessions build && uv run codetrials adr sessions show session_risky_001
uv run codetrials adr detections pack init --profile github-mcp-ci
uv run codetrials adr detect && uv run codetrials adr correlate
uv run codetrials adr incidents build && uv run codetrials adr score
uv run codetrials adr investigate incident_001
uv run codetrials adr response-plan incident_001
uv run codetrials adr respond incident_001 --dry-run
uv run codetrials adr respond incident_001 --confirm --no-dry-run
uv run codetrials adr export alert latest --format sigma --out adr-rule.sigma.yaml
uv run codetrials adr proof latest && uv run codetrials adr proof verify .codetrials/adr/latest/adr-proof.json
uv run codetrials adr report latest --out adr-report.html
```

## One-command demo pack

```bash
uv run codetrials adr demo-pack --scenario risky-agent-session --out adr-demo/
```

This honestly surfaces genuine control gaps as incidents; it does not fabricate a clean result.
