# Verified playbooks

A verified playbook is a reusable, public-safe recipe compiled from a **successful** WorkGraph.

## Compilation

A playbook records applicable requirement categories and risk domains, node types, required
guardrails, verification requirements, a `source_workgraph_hash`, and a reuse policy (confidence
required + whether human approval is required for sensitive domains). Playbooks cannot be compiled
from a failed graph. Sensitive-domain playbooks require a stricter reuse policy (high confidence +
human approval).

## Validation and verification

`validate` checks the schema; `verify` re-checks against the source workgraph hash and rejects
playbooks whose source did not verify (`PLAYBOOK_VERIFICATION_FAILED`).

## Matching and reuse

Matching compares a new requirement's objective and risk domain against the playbook. Low-confidence
matches require approval; a sensitive requirement never reuses a playbook whose risk domain does not
match. Applying a matched playbook generates a WorkGraph.

## Improvement loop

Feedback from future outcomes (node failures, retries, monitor pauses, human handoffs, release
holds, cost overruns, review burden) adjusts a playbook: negative feedback raises the required
confidence and adds human review; sustained positive feedback can lower the required confidence.
Updates are confirm-gated.
