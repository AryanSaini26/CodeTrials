# Agentic Change Control

CodeTrials v3.3 adds an agentic change assurance layer for AI-agent-authored software changes. It answers one narrow question: can this agent-authored change be trusted enough to approve, and can the decision be proven from source-free evidence?

It does not replace Snyk, SonarQube, Semgrep, GitHub Code Scanning, CodeQL, Dependabot, or code review. Those systems inspect source, dependencies, configuration, or review context. CodeTrials ingests their status buckets as evidence and combines them with agent/session/tool context, MCP posture, ADR/Trust/Gateway linkage, co-active change risk, policy decisions, and signed proofs.

## Control flow

The local demo path is:

1. Initialize `.codetrials/change/latest`.
2. Ingest a source-free change record.
3. Ingest external scanner status as bucketed evidence.
4. Link local Sensor, Gateway, ADR, Trust, and Red Team proof context where present.
5. Analyze co-active change risk from source-free overlap buckets.
6. Evaluate the change policy.
7. Build an evidence bundle.
8. Export local-demo provenance.
9. Sign and verify a change assurance proof.
10. Generate PR/check artifacts, reports, feeds, dashboard pages, and frontend Evidence Graph pages.

Every artifact is intentionally a public-safe projection. The backend stores hashes, counts, categories, reason codes, decisions, and recommendation states rather than source code, raw diffs, prompts, completions, logs, terminal output, repository identifiers, network locators, contact identifiers, credentials, or customer data.

## Core decisions

The policy emits one recommendation:

- `approve_with_evidence`
- `require_human_review`
- `block_until_fixed`
- `insufficient_evidence`

The recommendation is supported by a policy decision state, reason codes, evidence hashes, proof status, and a local-demo label. A blocked or review-required result is not a confirmed vulnerability claim; it is an assurance decision about whether the agentic change has enough trustworthy evidence to proceed.

## Trust boundary

Configured scanner and local fixture inputs are trusted as local evidence for the MVP. CodeTrials validates privacy boundaries and proof consistency, but it does not execute a vulnerability scan, inspect raw source, enforce a runtime sandbox, or verify a vendor’s internal scanner correctness. Those remain responsibilities of the upstream scanner, CI, and repository controls.
