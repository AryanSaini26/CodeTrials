# Agent Identity Fabric — privacy boundaries & threat model (v3.6)

The Agent Identity & Authorization Fabric is source-free by construction. This document records the
privacy boundary and the threat model for the identity area.

## Source-free invariant

Every identity artifact that is persisted, served over the API/SDK, rendered in the frontend, or
written into a demo pack contains only:

- **categories** (agent, provider, runtime, owner, delegator, claim type, delegation type),
- **buckets** (scope, time window, freshness, approval, validity, risk, count, confidence),
- **hashes** (agent identity, delegation, authorization envelope, evidence bundle, proof, artifact),
- **reason codes** (`IDENTITY_*`), decision states, and recommendation states, and
- **signatures**.

### Never stored or shown

Real names, emails, usernames, provider account IDs, org names, repo names, branch names, URLs,
tokens, secrets, prompts, completions, logs, raw traces, raw tool outputs, source code, diffs,
terminal output, file paths, customer data, or private comments. These are dropped at ingest and any
forbidden key, forbidden substring, secret-like value, or unsupported public claim fails validation.

## Enforcement points

1. **Ingest** — every ingest function maps inputs to categories/buckets and hashes identifiers,
   dropping unknown/forbidden keys.
2. **`find_forbidden_keys`** — the shared recursive guard runs on every artifact before it is
   returned or persisted.
3. **`identity/privacy.py`** — `assert_identity_public_artifact` rejects raw identity keys, forbidden
   private substrings, secret-like values (via the shared secret scanner), and fake-claim phrases;
   `check_public_artifact_tree` scans an artifact directory and reports **violation categories
   only**, never the offending value.
4. **API/SDK** — every response passes the forbidden-key guard before it is serialized.
5. **Frontend** — the `frontend/lib/privacy.ts` guard asserts view models are source-free in tests.

## Safety invariants (no live access changes)

- `allow_live_access_changes` and `allow_live_revocation` default to **false**, and a config that
  turns either on is **rejected**.
- Access review is always a **dry-run**; it recommends, it never grants or revokes.
- Revocation planning is a **dry-run** and **confirm-gated**. `apply_plan` refuses to execute live
  by default; even when nominally confirmed and allowed it only records intent for an out-of-band
  operator and performs no external call.
- No test makes a live external call.

## Threat model

| Threat | Mitigation |
| --- | --- |
| Real identity or secret leaks into an artifact | Ingest drops forbidden keys; `find_forbidden_keys` + `assert_identity_public_artifact` reject them; the privacy tree check catches persisted leaks. |
| Fake compliance / adoption claim in a public artifact | `FAKE_CLAIM_SUBSTRINGS` rejects unsupported public claims (SOC 2, "trusted by", "in production at", …). |
| Tampered proof presented as valid | Proofs are HMAC-signed and verified generically; any field change fails verification. |
| Auto-grant or auto-revoke of real access | Live access changes/revocation are config-disabled and rejected; review/revocation are dry-run and confirm-gated. |
| Path traversal / symlink escape when writing artifacts | `contained_output_path` and the tree scanner reject path escapes and symlinks. |
| Overbroad or orphaned agent authorization slips through | Scope-risk, temporal-validity, and the policy engine escalate to approval/deny/revoke with reason codes. |

## What the proof does and does not attest

The identity authorization proof attests the **recorded source-free evidence and the decision** — it
does not attest global runtime safety, and it never grants or revokes real access.
