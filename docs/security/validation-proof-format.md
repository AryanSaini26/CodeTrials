# Validation Proof Format

A **validation proof** is a signed, offline-verifiable attestation that a validation run
reached a particular decision over a digital twin. It binds the twin, the campaign, the run
result, the exploit graph, and the kernel/context proofs into one HMAC-SHA256 signature, and
carries only public-safe data.

## Schema (`proof_version` 1.0)

| Field | Meaning |
| --- | --- |
| `proof_version` | Format version (`1.0`). |
| `proof_id` | `ctvpf_` + truncated hash of the run id. |
| `created_at` | ISO-8601 timestamp. |
| `codetrials_version` | Producing CodeTrials version. |
| `twin_manifest_hash` | Hash of the twin manifest validated against. |
| `campaign_hash` | Hash of the campaign definition. |
| `run_result_hash` | Hash of the run result (scenarios + statuses + decisions). |
| `exploit_graph_hash` | Hash of the exploit graph. |
| `kernel_proof_hash` | Hash of the Agent Execution Kernel proof for the run cell. |
| `context_proof_hash` | Hash of the context proof. |
| `finding_hashes` | Hashes of the findings the run covered. |
| `validated_reason_codes` | Reason codes that were validated (see below). |
| `decision` | `block`, `allow`, or `inconclusive`. |
| `signature` | HMAC-SHA256 over the canonical JSON of all other fields. |

No raw source, diffs, paths, repo/company names, secrets, tokens, payloads, or production URLs
appear in a proof.

## Reason-code vocabulary

`VALIDATED_EXPLOIT_PATH`, `IDOR_VALIDATED`, `AUTH_BYPASS_VALIDATED`, `INJECTION_VALIDATED`,
`XSS_VALIDATED`, `PATH_TRAVERSAL_VALIDATED`, `SSRF_EGRESS_VALIDATED`, `DEPENDENCY_REACHABLE`,
`EXPLOITABILITY_NOT_REPRODUCED`, `VALIDATION_PROOF_INVALID`, `REGRESSION_PACK_FAILED`.

A finding is only labeled exploitable when the corresponding `*_VALIDATED` code is present from
a safe local reproduction. When a run cannot reproduce an exploit path, it records
`EXPLOITABILITY_NOT_REPRODUCED` — never "safe" or "exploitable".

## Signing and verification

The key comes from `CODETRIALS_VALIDATION_KEY` (a local default is used if unset). Verification
recomputes the signature over the canonical JSON; any tampered field invalidates the proof.

```bash
codetrials validation proof latest --out proof.json
codetrials validation proof verify proof.json
```

Verification is fully offline and requires no network access.
