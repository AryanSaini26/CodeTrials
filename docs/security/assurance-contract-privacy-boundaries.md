# Assurance contract privacy boundaries

The v4.1 Continuous Assurance layer is **source-free**. Every public artifact carries objective
categories, result statuses, severity/confidence/freshness buckets, artifact hashes, reason codes,
signatures, counts, dates, and remediation-state categories only.

## Threat model

The primary risk is leaking private data into a contract, result, proof, report, or demo pack. The
`contracts/privacy.py` guard (`assert_contract_public_artifact`, `check_public_artifact_tree`) runs
before any artifact is persisted or served and rejects:

- raw source, diffs, prompts, completions, logs, traces, tool i/o, and raw scanner payloads
- repository/branch/org names, URLs, employee/customer names, emails, usernames, file paths
- secrets, tokens, private keys, and webhook URLs (plus forbidden substrings like `ghp_`, `xoxb-`)
- destination/cloud identifier patterns
- fake claims: "guarantees security", "certified compliant", "replaces SIEM/IAM",
  "production-proven", "customer-validated", fabricated ROI/savings/incident-prevention/revenue

## Forbidden vs allowed

Allowed: objective category, result status, severity/confidence/freshness buckets, artifact hashes,
reason codes, signatures, counts, dates, remediation-state categories, `local_demo`/`sample`/
`pilot_candidate` labels. Forbidden: source code, raw diffs, prompts, completions, logs, repository
names, URLs, employee/customer names, emails, secrets, tokens, and raw scanner payloads.

This reinforces — and never weakens — the existing source-free invariants shared across CodeTrials.
