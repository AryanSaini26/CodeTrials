# Enterprise Evidence Router (v3.9)

The Evidence Router makes CodeTrials operationally useful inside enterprise security and engineering
workflows. It takes source-free, proof-backed agentic risk findings from the existing CodeTrials
subsystems and routes them — as OCSF/ECS events and destination-specific previews — into the SIEM,
SOAR, ticketing, ChatOps, GitHub, and incident-response tools teams already use.

## Positioning

- v3.8 Control Tower knows **what changed, what got worse, and what controls failed**.
- v3.9 Evidence Router **routes those proof-backed findings** into the tools teams already use.

CodeTrials is the **source-free evidence router for AI coding-agent risk**. It is **not a SIEM, not
a SOAR, not a ticketing system**, not a standalone ChatOps product, not hosted SaaS, not IAM/SSO/PAM,
and not another scanner. It **does not replace** Splunk, Elastic, Datadog, Jira, Linear, GitHub,
PagerDuty, Slack, or Okta — it complements them.

## Reuses existing systems (never rebuilds)

v3.9 consumes the signed source-free outputs of Control Tower (v3.8), Exposure (v3.7), Identity
(v3.6), MCP Trust (v3.5), Live GitHub/CI (v3.4), Change Assurance (v3.3), Gateway, ADR, and Trust
Center. It reuses the shared proof-signing, hashing, privacy/redaction, path-containment, benchmark,
demo-pack, and readiness helpers, and the v3.2–v3.8 Next.js design system. It never reimplements any
of them.

## Source-free by construction

Every public artifact carries categories, buckets, hashes, reason codes, and signatures only. It
never contains source code, diffs, prompts, completions, logs, traces, tool inputs/outputs, terminal
output, file paths, repo/branch/org names, usernames, emails, URLs, secrets, tokens, private keys,
webhook URLs, Slack channels, Jira project keys, Linear team IDs, PagerDuty service IDs, Splunk HEC
tokens, or Datadog/Elastic API keys. The `evidence_router/privacy.py` guard enforces this before any
artifact is persisted or served.

## Preview-first and confirm-gated

Exports are **preview-first**. Live exports are **dry-run/confirm-gated** and disabled by default; a
live send requires an explicit confirm and a config with `allow_live_exports: true`. Even when
confirmed, no live external call is made in tests, and no destination identifiers or secret values
are ever stored.

## No fabricated claims

The Evidence Router makes no fake customer, logo, testimonial, revenue, production, compliance,
certification, or ROI claims.
