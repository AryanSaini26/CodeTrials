# GitHub relying-party enforcement

Require stronger assurance for more consequential GitHub actions, reusing the existing v3.4 webhook
bridge (`exchange/github_adapter.py`).

## Webhook hardening (Ticket 026)

`verify_github_webhook` delegates to `live.webhook.verify_request`: `X-Hub-Signature-256` verification
with constant-time comparison, delivery-id deduplication, event/action handling, and **no raw-body or
secret persistence**. An invalid signature is rejected before any business logic; duplicate deliveries
are idempotent.

## Event normalization (Ticket 027)

`normalize_github_event` produces a source-free `GithubAdmissionRequest`: installation category, org/
repo/pr/commit **hashes**, actor category (agent/human/hybrid/unknown), agent-vendor category, event
category, proposed action, protected-path category, workflow-change indicator, merge intent, and
existing check state — with an explicit `attribution_confidence`. Names, repository identifiers, URLs,
and raw payload fields never appear.

## Action profiles & repository policy (Ticket 028)

More consequential actions map to stronger profiles: metadata read and PR write are ordinary;
workflow-file changes and protected-path writes map to `github_workflow_change`; merges map to
`github_merge_gate`. Repository policy cannot expand the enterprise policy, and unknown actor or
missing passport never silently passes (an admit is escalated to `approval_required`).

## Check runs & re-evaluation (Tickets 029-030)

`GithubDecision.check_run_preview` renders a source-free Check Run (`success` / `neutral` /
`action_required` / `failure`) with a reason-code summary, receipt hash, next action, and offline
verify instructions — **dry-run and confirm-gated**; nothing publishes or merges automatically.
`needs_reevaluation` recomputes a decision when the head SHA changes, the passport expires, evidence
freshness crosses a threshold, policy/authority changes, a posture event arrives, a key/issuer is
revoked, workflow/protected-path scope changes, or the previous permit expires — so a stale success
cannot authorize a merge.
