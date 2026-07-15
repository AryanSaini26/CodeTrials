# Pilot appliance privacy boundaries

The v4.0 pilot appliance and assessment are **source-free**. Every public artifact carries
categories, buckets, hashes, reason codes, and signatures only.

## Threat model

The primary risk is leaking private data into a public artifact, a demo pack, a report, or a
rendered UI. The `pilot_appliance/privacy.py` guard (`assert_pilot_public_artifact`,
`check_public_artifact_tree`) runs before any artifact is persisted or served and rejects:

- recursive forbidden and raw keys (raw connector payloads, webhook URLs, Slack/Jira/Linear/
  PagerDuty/Splunk/Datadog identifiers, tokens, secrets, private keys, emails, usernames, org/repo/
  branch names, URLs, file paths, raw review notes, customer names)
- forbidden substrings (`ghp_`, `xoxb-`, `-----begin `, `api_key=`, `bearer ey`, …)
- destination/cloud identifier patterns (`https?://`, `hooks.slack.com`, `.atlassian.net`,
  `.pagerduty.com`, `arn:aws:iam::…`, `AKIA…`)
- secret-like values via the shared `scan_and_redact` helper
- unsupported public (fake) claims, including fake ROI, revenue, customer, and compliance claims

## Allowed public fields

pilot/assessment/scope/finding/evidence/proof hashes, deployment profile, install-mode bucket,
source category, connection status bucket, assessment phase bucket, finding/risk/severity/priority/
remediation/owner/review-status/success-metric/renewal-signal/report-status/export-status buckets,
proof status/signature, reason code, artifact hash, and the `local_demo`/`sample`/`pilot_candidate`
label.

## Forbidden public fields

Source code, raw diffs, prompts, completions, logs, raw traces, tool inputs/outputs, terminal
output, file paths, repo/branch/org names, usernames, emails, URLs, secrets, tokens, private keys,
webhook URLs, destination identifiers, customer data, and any fake customer/logo/testimonial/
revenue/production/compliance/ROI claim.

This reinforces — and never weakens — the existing source-free invariants shared across CodeTrials.
