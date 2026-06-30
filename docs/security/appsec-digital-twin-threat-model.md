# AppSec Digital Twin and Validation Lab — Threat Model

This document describes what the AppSec Digital Twin and Autonomous Exploit Validation Lab
defends against, what it explicitly will not do, and the assumptions behind its safety
guarantees.

## Assets

- The application source under analysis (private; never leaves the host).
- Discovered surface, auth model, and data model (public-safe: categories, hashes, counts).
- Validation runs, exploit graphs, and signed validation proofs (public-safe).
- The HMAC signing key (`CODETRIALS_VALIDATION_KEY`); a local default is used if unset.

## Adversaries and concerns

1. **A malicious or buggy AI agent driving the lab.** Validators run inside the Agent
   Execution Kernel with brokered filesystem/network/process/secret access and
   snapshot/rollback. The lab cannot reach the network egress broker to contact external
   hosts, and destructive scenario verbs are rejected at parse time.
2. **An operator trying to weaponize the tool.** The lab has no offensive module: it produces
   no working exploit payloads, no third-party or production targets, and no exploit
   instructions. Campaigns target only the local twin.
3. **A tamperer altering a proof or report.** Validation proofs are HMAC-SHA256 signed over
   canonical JSON; verification recomputes the signature. Any field change invalidates it.
4. **Accidental leakage of sensitive data into public artifacts.** Public artifacts carry only
   categories, CWE/CVE IDs, hashes, buckets, decisions, and reason codes. Raw source, diffs,
   file paths, repo/company names, secrets, tokens, payloads, and production URLs are never
   included. Personas use fake tokens; only hashes are exported.

## Non-goals (explicit refusals)

- No exploitation of real, third-party, or production systems.
- No denial-of-service, mass scanning, or detection-evasion functionality.
- No auto-merge of code and no auto-exploitation.
- No claim of exploitability without a safe, local, reproducible result. Findings that cannot
  be reproduced are recorded as `EXPLOITABILITY_NOT_REPRODUCED`, never as "safe" or "exploitable".

## Assumptions

- The host running CodeTrials is trusted and isolated; the twin backend is `local-sim`.
- The kernel brokers are configured to deny external egress during validation.
- Reviewers treat `local fixture` and `demo` results as such — not as real-world claims.

## Reason codes

Validation outcomes are expressed with a fixed vocabulary (see
[validation-proof-format.md](validation-proof-format.md)), including `IDOR_VALIDATED`,
`AUTH_BYPASS_VALIDATED`, `INJECTION_VALIDATED`, `SSRF_EGRESS_VALIDATED`,
`DEPENDENCY_REACHABLE`, `EXPLOITABILITY_NOT_REPRODUCED`, and `VALIDATION_PROOF_INVALID`.
