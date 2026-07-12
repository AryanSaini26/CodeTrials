# External Scanner Evidence Bridge

CodeTrials v3.3 treats scanner output as evidence, not source material.

Snyk, SonarQube, Semgrep, GitHub Code Scanning, CodeQL, Dependabot, and similar tools remain the systems that inspect source, dependencies, configuration, and repository security signals. CodeTrials consumes a source-free status projection from those systems so agentic change policy can reason about scanner posture alongside agent context and proofs.

## Stored scanner fields

The scanner bridge stores:

- scanner category
- scanner status bucket
- issue-count bucket
- highest-severity bucket
- scan freshness bucket
- scan scope bucket
- blocking/advisory bucket
- artifact hash
- reason code

It rejects forbidden private keys and does not persist raw findings, code snippets, exact issue text, repository identifiers, network locators, file locations, people, credentials, or customer data.

## Policy use

Scanner evidence can lead to:

- `approve_with_evidence` when scanner status is passed and other context is low risk.
- `require_human_review` when scanner status is warning, stale, partial, or combined with risky agent context.
- `block_until_fixed` when scanner status/severity indicates a critical or blocking signal.
- `insufficient_evidence` when scanner evidence is missing and policy requires it.

The result is an assurance decision. It should be read as “the change does or does not have enough safe evidence,” not as CodeTrials independently confirming a vulnerability.

## Demo fixtures

Fixture scanner names and statuses are deterministic local-demo data. They model integration shapes and policy behavior only. They are not real customer scanner results and do not imply production usage.
