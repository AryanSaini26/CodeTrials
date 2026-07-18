# v4.5 answer engine

Allowed support states are:

- `verified`
- `verified_with_limitations`
- `partially_supported`
- `stale`
- `conflicting`
- `unsupported`
- `requires_human_answer`
- `not_applicable`

Every answer carries requirement version, evidence hashes, verification result, freshness, source
system, provenance, limitations, human approval status, answer version, and signature status.
Unsupported answers remain visibly unsupported.

