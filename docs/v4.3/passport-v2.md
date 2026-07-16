# Assurance Passport v2

Passport v2 (`exchange/passport_v2.py`) binds an agent identity and its delegated authority to
*current* CodeTrials evidence, wrapped in a public-key Envelope v2 so an enterprise verifies it with
only the vendor's public key.

## Payload (source-free)

```
schema_version: "2.0"
passport_id, issuer_id
subject: { agent_id_hash, agent_category, release_digest }
authority_hash            # hash of the delegated authority (exchange/delegation.py)
evidence_manifest_hash    # hash of the evidence manifest (exchange/evidence_manifest.py)
assurance_profiles: [ ... action profile ids ... ]
objective_statuses: { category: met | at_risk | breached | insufficient_evidence | not_applicable }
evidence_freshness: { category: fresh | current | stale | ... }
issued_at, valid_from, expires_at, revocation_ref
privacy_profile: "source_free", provenance, limitations
```

There is **no A-F grade and no exact "safe agent" score** — only objective statuses and action
profiles. Public fields are source-free; the privacy guard rejects any leak.

## Evidence binding (Ticket 012)

The evidence manifest is a deterministic list of `(category, artifact_hash, schema_version,
verification_status, freshness_status, required)` over existing CodeTrials proofs. The manifest hash
covers the sorted entries, so changing any referenced evidence changes the hash and invalidates the
passport. Missing/unverified required evidence yields `insufficient_evidence`; private artifact
bodies are never copied in.

## Action profiles (Ticket 013)

Trust depends on the action. Each profile (`github_metadata_read`, `github_pr_write`,
`github_workflow_change`, `github_merge_gate`, `ci_trigger`, `mcp_read_only_tool`,
`mcp_mutating_tool`, `mcp_sensitive_data_tool`, `internal_api_read`, `internal_api_mutation`)
declares required evidence, max evidence age, required scopes, the worst acceptable objective status,
human-approval rules, max permit lifetime, and blocking reason codes. An agent can qualify for
`github_metadata_read` while being refused `github_workflow_change`.

## Delegated authority (Ticket 014)

Delegated authority binds sponsor → delegator → vendor → agent → task/resource with explicit granted
and prohibited scopes, a validity window, a delegation depth, and a parent-authority hash.
Validation rejects: missing parent, recursive delegation, excessive depth, scope expansion beyond
the parent (confused deputy), expired authority, an unrelated subject, and mutation under read-only
authority. A child may only ever narrow its parent.

## Lifecycle (Ticket 015)

`mint_passport` signs a spec into an envelope; `verify_passport` checks signature/type, version,
time bounds, and revocation (deeper evidence/authority/profile checks are the admission evaluator's
job, Phase 3). `migrate_v1` adapts a legacy HMAC passport into a v2-shaped reading marked
`migrated_from: v1` / `provenance: migrated_local` — never silently re-signed.
