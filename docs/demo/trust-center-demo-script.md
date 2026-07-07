# Trust Center demo script

A deterministic, local walkthrough of the Agent Trust Center. All data is fixture/local; no external
services. **Not a certification or compliance claim.**

## Setup

```bash
uv sync --all-groups
uv run codetrials trust init --out .codetrials/trust/latest
```

## Story

A company wants to roll out Claude Code, Codex, Cursor, and Copilot agents, MCP tools, and
AI-generated PR workflows — but security, legal, compliance, customers, and leadership want proof the
rollout is governed. CodeTrials:

1. Indexes evidence from Gateway, Enterprise, Red Team, ADR, Skillchain, WorkGraph, and AgentOps
   proofs plus audit logs.
2. Builds a governance inventory and measures evidence freshness.
3. Evaluates core controls and maps them to ISO 42001, NIST AI RMF, EU AI Act readiness, and SOC 2
   themes.
4. Scores trust posture in buckets, finds gaps, and generates a remediation roadmap.
5. Answers a customer security questionnaire from evidence (flagging anything unsupported).
6. Generates a redacted customer-facing Trust Center and a signed trust proof.

## Commands

```bash
uv run codetrials trust evidence index
uv run codetrials trust evidence freshness
uv run codetrials trust inventory build
uv run codetrials trust controls evaluate
uv run codetrials trust frameworks map --framework iso-42001
uv run codetrials trust score
uv run codetrials trust gaps analyze
uv run codetrials trust questionnaire generate --profile customer-security-review
uv run codetrials trust questionnaire answer --out security-questionnaire.md
uv run codetrials trust center generate --out trust-center.html
uv run codetrials trust proof latest
uv run codetrials trust proof verify .codetrials/trust/latest/trust-proof.json
uv run codetrials trust report --out agent-trust-report.html
```

## One-command demo pack

```bash
uv run codetrials trust demo-pack --scenario ai-agent-governance-review --out trust-demo/
```

This honestly surfaces missing evidence and gaps; it never fabricates compliance.
