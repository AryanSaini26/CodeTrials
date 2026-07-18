# CodeTrials v4.5 architecture

TrustOps is a local-first review-answer layer above existing CodeTrials evidence systems.

```text
question intake -> requirement registry -> evidence graph -> support evaluator
       -> human approval -> answer evidence record -> trust center / buyer room
       -> signal impact -> stale/conflict attenuation -> republish
```

All public outputs pass a source-free privacy guard before persistence. Private customer-supplied
review inputs live only beneath `.codetrials/trustops/private/` and are never copied to public
exports, readiness reports, demos, telemetry, or git.

## Determinism

Artifacts use sorted JSON serialization, UTC timestamps, stable reason codes, and content hashes.
Missing evidence maps to `unsupported` or `requires_human_answer`, never `verified`.

