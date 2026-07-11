# Market Privacy Boundaries

CodeTrials Public Launch Surface artifacts are designed for source-free public demos.

The Public Launch Surface is designed for public and buyer-facing demo artifacts. It must stay
source-free and category-only.

## Allowed

- Buyer persona category.
- Company-size and industry buckets.
- Agent, tool, integration, and source-system categories.
- Risk, maturity, qualification, pilot-scope, evidence, gap, remediation, and confidence buckets.
- Artifact hashes and proof status.
- Redacted summaries.
- local_demo, sample, design_partner_candidate, pilot_candidate, and paid_assessment_candidate
  labels.

## Disallowed

- Source code, prompts, implementation logs, raw traces, diffs, terminal output, and hidden
  verification output.
- Repository identifiers, file paths from private repositories, private comments, and raw tool
  responses.
- Names, emails, account identifiers, payment data, private notes, secrets, and secret values.
- Unsupported customer, production, commercial-outcome, testimonial, logo, compliance, or audit
  approval claims.

## Operational rule

If a real buyer engagement needs private data, store it outside public launch artifacts. Public
assets should contain only source-free summaries and references that are safe to show in a local
demo.
