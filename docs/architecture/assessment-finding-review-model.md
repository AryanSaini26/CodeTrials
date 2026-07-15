# Assessment finding and review model

## Finding model

Findings are collected across the platform and normalized into one source-free list. Each finding
carries: `finding_hash`, `source_system_category`, `finding_category`, `risk_bucket`,
`severity_bucket`, `priority_bucket`, `affected_surface_bucket`, `evidence_hashes`,
`proof_status_bucket`, `remediation_category`, `owner_category`, `limitations`, and `reason_codes`.

Findings are **deduplicated** by finding hash and by `source_system_category:finding_category`, and
a priority bucket is assigned (escalated to `critical` when a proof is invalid). No private data
appears — categories, buckets, and hashes only.

## Review model

The review workflow is lightweight and source-free. Review states are: `new`, `triaged`,
`accepted_risk`, `needs_fix`, `false_positive`, `fixed`, `deferred`, `insufficient_evidence`.

Each review carries `finding_hash`, `review_status_bucket`, `review_note_category`, `owner_category`,
`review_confidence_bucket`, `updated_at_bucket`, and `reason_codes`. There are **no raw notes** — the
note is collapsed to a note *category* — and no real identities. Review updates are **dry-run by
default and confirm-gated**.

The review summary counts findings by status bucket so a buyer can see how many findings were
triaged and fixed during the pilot.
