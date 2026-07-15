# Control Tower — privacy boundaries & threat model (v3.8)

Continuous agentic exposure management is source-free by construction. This document records the
privacy boundary and the threat model for the Control Tower area.

## Source-free invariant

Every Control Tower artifact that is persisted, served over the API/SDK, rendered in the frontend, or
written into a demo pack contains only:

- **categories** (snapshot-source, drift, control, SLO, trend, mobilization, export, feed),
- **buckets** (drift/control/SLO status, risk, priority, confidence, freshness, count, period),
- **hashes** (snapshot/previous-snapshot/delta, control, exposure graph, agent identity, change,
  evidence bundle, proof, artifact),
- **reason codes** (`CONTROL_TOWER_*`) and decision states, and
- **signatures**.

### Never stored or shown

Source code, diffs, prompts, completions, logs, traces, tool inputs/outputs, terminal output, file
paths, repo/branch/org names, URLs, emails, usernames, secrets, tokens, private keys, real
SIEM/webhook/Slack/Jira/Linear/PagerDuty destinations, cloud account ids, customer data, or
fabricated customer/revenue/production/compliance/breach claims.

## Enforcement points

1. **Adapters** re-hash every upstream identifier and only read already-source-free artifacts.
2. **`find_forbidden_keys`** runs on every artifact before it is returned or persisted.
3. **`control_tower/privacy.py`** — `assert_control_tower_public_artifact` rejects raw destinations,
   webhook URLs, Slack/Jira/Linear/PagerDuty/SIEM identifiers, cloud/IAM identifiers, forbidden
   substrings, secret-like values, and fake claims; `check_public_artifact_tree` scans an artifact
   directory reporting **violation categories only**.
4. **API/SDK** — every response passes the forbidden-key guard before serialization.
5. **Frontend** — `frontend/lib/privacy.ts` asserts view models are source-free in tests.

## Threat model

| Threat | Mitigation |
| --- | --- |
| A webhook URL, channel, or destination leaks into an artifact | Raw destination keys and URL/webhook patterns are rejected. |
| A real Slack/Jira/PagerDuty identifier or token leaks | Raw identifier keys and token prefixes (xoxb-, ghp_) are rejected. |
| A real cloud account or IAM principal leaks | ARN/AKIA patterns are rejected. |
| A fabricated compliance/adoption/breach claim | `FAKE_CLAIM_SUBSTRINGS` rejects unsupported public claims. |
| A tampered proof presented as valid | Proofs are HMAC-signed and verified generically; any field change fails. |
| A background daemon or live scan | No daemon is started by default; monitoring is local and fixture-first. |
| Path traversal / symlink escape when writing | `contained_output_path` and the tree scanner reject path escapes and symlinks. |

The continuous-monitoring proof attests the **recorded posture evidence over time** — not global
runtime safety — and never exports or remediates.
