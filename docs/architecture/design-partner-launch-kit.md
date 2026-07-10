# Design Partner Launch Kit architecture

The CodeTrials Design Partner Launch Kit turns existing local-first product surfaces into a
repeatable buyer workflow for AI Coding Agent Security Assessment conversations. It does not create
a new execution engine. It packages source-free summaries from the Console, Pilot Runtime, Agent
Telemetry Sensor, Gateway, ADR, Trust Center, Red Team, proof, dashboard, API, SDK, and report
modules.

## Purpose

The Launch Kit is designed for early design-partner and paid-assessment conversations where the
buyer needs to understand:

- what AI coding agents are doing in their engineering workflow;
- where security, governance, and reliability risks appear;
- what evidence CodeTrials can generate without ingesting private source content;
- which next step is appropriate: feedback call, design-partner pilot, paid assessment, narrower
  pilot, or no-fit closeout.

All generated Launch artifacts are labeled `local_demo`, candidate, or buyer-provided depending on
the source. Generated examples must not be presented as customer-approved outcomes.

## Control flow

```text
Buyer discovery
    ↓
Source-free intake and qualification
    ↓
Pilot scope, mutual action plan, and success criteria
    ↓
Existing CodeTrials evidence surfaces
    ↓
Assessment package and security review package
    ↓
Proposal, outreach, demo scripts, pilot summary, and case-study draft
    ↓
Aggregate Launch report and demo pack
```

The Launch Kit calls existing modules through stable writer functions and CLI commands. The package
therefore remains local-first: Markdown, JSON, and HTML are written to disk and can be reviewed
offline.

## Artifact ownership

Launch artifacts are intentionally buyer-facing summaries. They may reference hashes, categories,
counts, readiness states, policy outcomes, and proof verification states. They should not copy
private repository contents, prompts, terminal logs, raw diffs, secret values, repo URLs, person
names, or customer identifiers.

The default local workspace is:

```text
.codetrials/launch/latest/
```

Standalone demo packs are written wherever the operator chooses:

```text
codetrials launch demo-pack --scenario ai-coding-agent-security-assessment --out launch-demo/
```

## Reused systems

| Launch need | Reused CodeTrials surface |
|---|---|
| Overall product posture | Unified Console summaries |
| Live-shaped pilot evidence | Production Pilot Runtime |
| Agent telemetry categories | Agent Telemetry Sensor Runtime |
| Tool and MCP policy evidence | Agent Access Gateway |
| Detection/response narrative | Agent Detection Response |
| Trust and governance evidence | Agent Trust Center |
| Attack-validation evidence | Continuous Agent Red Team |
| Proof integrity | Existing proof bundles and verifiers |
| Buyer pages | Dashboard routes and offline reports |
| Automation | API and SDK clients |

## What must not be rebuilt

- Do not create another telemetry ingestion pipeline inside Launch.
- Do not create another risk engine inside Launch.
- Do not create another proof format inside Launch.
- Do not create another dashboard backend for private artifact rendering.
- Do not import private files into buyer-facing documents.

Launch is packaging and narration, not a duplicate control plane.

