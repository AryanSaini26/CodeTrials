# WorkGraph redaction boundaries

WorkGraph is **public-safe by construction**. Node descriptions and requirement text are hashed;
public artifacts carry only categories, buckets, decisions, reason codes, hashes, and signatures.

## Never in a public artifact

```text
source code, raw diffs, raw logs, raw traces, prompts, Slack/Jira/Linear text,
PR body text, issue body text, file paths, repo names, company names, usernames,
emails, real secrets, hidden test output, private comments, raw tool responses,
raw terminal output, production URLs, customer data, session tokens, database rows,
payment data, incident private notes, individual engineer rankings,
individual productivity scores
```

## Allowed

```text
requirement category, node category, task category, agent category, risk bucket,
complexity bucket, guardrail profile, approval category, cost bucket, latency bucket,
review burden bucket, verification status, integration status, release decision bucket,
playbook category, reason code, artifact hash, proof signature, redacted summary,
confidence bucket
```

## Enforcement

- Requirement text is reduced to a redacted `public_safe_summary` and referenced by an opaque
  `raw_private_ref` hash; node descriptions are stored as `description_hash`.
- `codetrials.workgraph.common.find_forbidden_keys` (shared with rollout) walks any artifact and
  returns forbidden keys; graph validation fails if a graph contains forbidden keys.
- Every module has a privacy test, and the v2.0 readiness end-to-end smoke scans the full pipeline
  output plus the proof.
