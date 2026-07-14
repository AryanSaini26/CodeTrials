# Agentic Exposure — privacy boundaries & threat model (v3.7)

Agentic Exposure Management is source-free by construction. This document records the privacy
boundary and the threat model for the exposure area.

## Source-free invariant

Every exposure artifact that is persisted, served over the API/SDK, rendered in the frontend, or
written into a demo pack contains only:

- **categories** (node/edge/choke-point/remediation/scorecard categories),
- **buckets** (exposure, blast-radius, path status, risk, coverage, freshness, count),
- **hashes** (exposure graph/node/edge, agent/delegation/envelope, evidence bundle, proof, artifact),
- **reason codes** (`EXPOSURE_*`) and decision states, and
- **signatures**.

### Never stored or shown

Source code, raw diffs, prompts, completions, logs, traces, tool inputs/outputs, terminal output,
file paths, repo/branch/org names, URLs, emails, usernames, secrets, tokens, private keys, real
cloud account identifiers, real IAM principal names, customer data, or fabricated
customer/revenue/production/compliance/breach claims. These are dropped at ingest and any forbidden
key, raw label, cloud/IAM identifier, secret-like value, or unsupported public claim fails
validation.

## Enforcement points

1. **Adapters** re-hash every upstream identifier and only read already-source-free artifacts.
2. **`find_forbidden_keys`** runs on every artifact before it is returned or persisted.
3. **`exposure/privacy.py`** — `assert_exposure_public_artifact` rejects raw exposure keys, raw
   cloud/IAM identifiers, forbidden substrings, secret-like values, and fake-claim phrases;
   `check_public_artifact_tree` scans an artifact directory reporting **violation categories only**.
4. **API/SDK** — every response passes the forbidden-key guard before serialization.
5. **Frontend** — `frontend/lib/privacy.ts` asserts view models are source-free in tests.

## Threat model

| Threat | Mitigation |
| --- | --- |
| A real name, URL, repo/path, or secret leaks into an artifact | Adapters re-hash; `find_forbidden_keys` + `assert_exposure_public_artifact` reject them; the tree scan catches persisted leaks. |
| A real cloud account or IAM principal leaks | Cloud/IAM identifier patterns (ARN, AKIA) are rejected. |
| A fake compliance/adoption/breach claim | `FAKE_CLAIM_SUBSTRINGS` rejects unsupported public claims. |
| A tampered proof presented as valid | Proofs are HMAC-signed and verified generically; any field change fails. |
| Live cloud/network scanning | No adapter or endpoint scans real clouds, providers, or networks; simulations are fixture-first. |
| Exploit generation | The simulator is non-exploitative — it reasons over reachability buckets, never generating payloads. |
| Path traversal / symlink escape when writing | `contained_output_path` and the tree scanner reject path escapes and symlinks. |

See [exposure-remediation-boundaries.md](exposure-remediation-boundaries.md) for the remediation
safety model. The exposure proof attests the **recorded source-free evidence and result** — not
global runtime safety — and never applies remediation.
