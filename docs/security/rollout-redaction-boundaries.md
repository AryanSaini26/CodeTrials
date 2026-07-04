# Rollout redaction boundaries

Rollout Intelligence is **aggregate-only**. Public artifacts carry buckets, categories, decisions,
reason codes, hashes, and signatures — nothing else.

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
team bucket, repo bucket, agent category, task category, risk bucket, cost bucket,
latency bucket, adoption bucket, retention bucket, review burden bucket,
policy decision bucket, intervention bucket, safe delegation bucket,
value proxy bucket, reason code, artifact hash, proof signature, redacted summary,
confidence bucket
```

## Enforcement

`codetrials.rollout.evidence.find_forbidden_keys` walks any artifact and returns forbidden keys.
Every analysis module has a privacy test asserting no forbidden keys/values, and the v1.9 readiness
end-to-end smoke check scans the full pipeline output plus the proof. Team and repo identifiers are
hashed or bucketed; no individual engineer is ever named or ranked.
