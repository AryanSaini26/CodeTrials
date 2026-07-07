# Trust Center redaction boundaries

Every public Trust Center artifact carries only public-safe fields and passes an automated
forbidden-key check (`find_forbidden_keys == []`, reused from `gateway.common`).

## Never included

```text
source code, raw diffs, raw logs, raw traces, prompts, Slack/Jira/Linear text, PR/issue body text,
file paths, repo names, company names, usernames, emails, real secrets, secret values, hidden test
output, private comments, raw tool responses, raw terminal output, production URLs, customer data,
session tokens, database rows, payment data, incident private notes, individual engineer rankings,
individual productivity scores
```

## Allowed

```text
agent category, agent identity hash, tool/server/integration category, credential-scope category,
permission category, data label, policy category, control category, framework category, evidence
category, evidence freshness bucket, trust score bucket, gap category, questionnaire category, proof
status, reason code, artifact hash, proof signature, redacted summary, confidence bucket
```

The re-export of `find_forbidden_keys` through `codetrials.trust.common` means the redaction boundary
is defined once for the whole platform. Evidence exception reasons are caller-provided; if a reason
would contain forbidden data it is redacted to `[redacted]`.
