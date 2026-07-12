# Change Policy Engine

The CodeTrials change policy engine converts source-free evidence into a recommendation and decision state. It is intentionally small and transparent: no hidden model call, no source parsing, and no private artifact expansion.

## Inputs

The engine reads bucketed projections from:

- change record
- scanner evidence
- agentic context
- co-active change risk

The important inputs are scanner status/severity, MCP posture, Gateway decision, ADR detection bucket, Trust gap bucket, co-active conflict bucket, CI status, review status, sensitive-area bucket, and evidence availability.

## Outputs

The engine writes:

- `recommendation`
- `decision_state`
- `confidence_bucket`
- `reason_codes`
- `blocking_signals`
- `review_signals`
- public-safe explanation text

Recommendation states map to decision states:

- `approve_with_evidence` → `change_approved_with_evidence`
- `require_human_review` → `change_requires_review`
- `block_until_fixed` → `change_blocked_until_fixed`
- `insufficient_evidence` → `change_insufficient_evidence`

## Blocking versus review

Blocking signals are reserved for evidence that should stop the change, such as critical scanner evidence, a critical ADR signal, or invalid evidence. Review signals ask a human to inspect the situation because context is risky or incomplete: high MCP posture, approval-required Gateway outcome, Trust gaps, co-active change conflicts, CI failure, or warning scanner evidence.

The policy does not claim to know whether the code is correct. It decides whether the agent-authored change has enough trustworthy, source-free evidence to proceed.
