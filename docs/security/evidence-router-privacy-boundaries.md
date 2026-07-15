# Evidence Router privacy boundaries

The Evidence Router is **source-free**. Every public artifact carries categories, buckets, hashes,
reason codes, and signatures only.

## Threat model

The threat model is: a routed artifact, preview, event, proof, feed, report, or demo pack must never
leak private data into a destination platform, a bundled fixture, or a rendered UI. The
`evidence_router/privacy.py` guard (`assert_router_public_artifact`, `check_public_artifact_tree`)
runs before any artifact is persisted or served and rejects:

- recursive forbidden keys and raw router keys (webhook URLs, Slack channels, Jira project keys,
  Linear team IDs, PagerDuty service IDs, Splunk HEC tokens, Datadog/Elastic API keys, tokens,
  secrets, private keys, emails, usernames, URLs, repo/branch/org names, file paths, raw provider
  payloads)
- forbidden substrings (`ghp_`, `xoxb-`, `-----begin `, `api_key=`, `bearer ey`, …)
- destination/cloud identifier patterns (`https?://`, `hooks.slack.com`, `.atlassian.net`,
  `.pagerduty.com`, `.datadoghq.com`, `arn:aws:iam::…`, `AKIA…`)
- secret-like values via the shared `scan_and_redact` helper
- unsupported public (fake) claims

## Allowed public fields

Finding/source/evidence/proof hashes, destination profile/category, routing policy decision, export
mode/status buckets, event schema category, alert/ticket category, severity/priority/owner/risk/
control/SLO/drift buckets, remediation category, proof status/signature, reason code, artifact hash,
and the `local_demo`/`sample`/`pilot_candidate` label.

## Forbidden public fields

Source code, raw diffs, prompts, completions, logs, raw traces, tool inputs/outputs, terminal
output, file paths, repo/branch/org names, usernames, emails, URLs, secrets, tokens, private keys,
webhook URLs, Slack channel IDs, Jira project keys, Linear team IDs, PagerDuty service IDs, Splunk
HEC tokens, Datadog/Elastic API keys, customer data, and any fake customer/logo/testimonial/revenue/
production/compliance claim.

This reinforces — and never weakens — the existing source-free invariants shared across CodeTrials.
