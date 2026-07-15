# Security review package model

The security review package (`codetrials assessment security-review-package`) is the source-free
bundle a buyer's security team needs to approve a pilot. It documents CodeTrials' privacy and
deployment model so the team can review it directly.

## Contents

architecture overview, data handling, source-free privacy model, no-source-code policy,
no-raw-prompt/log/diff policy, local deployment model, secrets handling, retention/deletion policy,
least-privilege GitHub permissions, webhook verification, MCP handling, CI handling, scanner-evidence
handling, proof model, threat model, subprocessors (none in local mode), FAQ, and a security review
checklist.

## Boundaries

- The package is **source-free** and passes the privacy guard.
- It makes **no** compliance, certification, customer, revenue, or ROI claims. Instead of claiming a
  certification, it documents the privacy model so the buyer's team can review it.
- GitHub permissions are **least-privilege** and explainable; no write access is required for the
  assessment.
- Retention/deletion is **local and operator-controlled**: `pilot-appliance clean --confirm` and
  `assessment clean --confirm` delete the local stores. There is no remote retention.
- In local self-hosted mode there are **no subprocessors** — no data leaves your infrastructure.
