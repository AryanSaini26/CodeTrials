# Agentic Change Evidence Graph

The Evidence Graph is the product shape for CodeTrials v3.3:

`Agent → Change → Tool/MCP → Scanner Evidence → ADR → Trust → Policy Decision → Proof`

The graph is not a source-code graph. It is a source-free assurance graph made from categories, buckets, hashes, reason codes, and proof signatures.

## Nodes

- Agent: agent category, session hash, trace hash, and source-system category.
- Change: change hash, PR hash, data label, CI status bucket, review status bucket, and surface/risk buckets.
- Tool/MCP: tool category, permission category, credential-scope category, Gateway decision, and MCP posture bucket.
- Scanner Evidence: scanner-name category, scanner status bucket, issue-count bucket, severity bucket, scope bucket, and freshness bucket.
- ADR/Trust: incident/gap buckets plus proof hashes from existing local subsystems.
- Policy Decision: recommendation, decision state, confidence bucket, reason codes, and next action.
- Proof: signed artifact hashes and verification status.

## Why graph-first

Agentic changes fail in ways a scanner alone cannot explain: missing context, risky tool posture, conflicting parallel edits, stale evidence, or weak provenance. The graph shows which upstream evidence changed the recommendation without exposing the underlying private material.

## Consumers

The same evidence projection is reused by:

- CLI commands such as `codetrials change report`, `codetrials change feed trust`, and `codetrials change feed intelligence`.
- GitHub PR comment/check artifacts.
- The FastAPI dashboard.
- The Next.js `/change` frontend pages.
- Readiness checks and deterministic benchmark fixtures.

That shared model keeps the product consistent: if the CLI says a change requires review because MCP posture is high and scanner evidence passed, the dashboard and frontend say the same thing.
