# Continuous monitoring — renewal path

The assessment establishes a source-free baseline of AI coding-agent risk. The renewal path turns
that one-time baseline into ongoing coverage via the Control Tower (v3.8) and Evidence Router (v3.9).

## From assessment to continuous monitoring

- The assessment produces findings, a remediation roadmap, a signed proof, and pilot success
  metrics.
- Continuous monitoring keeps the baseline current: weekly source-free posture snapshots, risk-drift
  detection, continuous control validation, policy SLO tracking, signed continuous evidence, and
  buyer-ready digests.
- The Evidence Router routes proof-backed findings into the buyer's existing SIEM/ticketing/ChatOps
  workflows (preview-first, dry-run/confirm-gated).

## Renewal signal

The pilot produces a `renewal_signal_bucket` (`strong`, `moderate`, `weak`, `none`) derived honestly
from the findings and proof coverage — never from fabricated ROI. The renewal proposal
(`codetrials assessment renewal-proposal`) is source-free and makes no fabricated ROI, revenue,
customer, or compliance claims.

## Boundaries

Continuous monitoring is the same source-free, local-first platform — not hosted SaaS. See the
[AI Coding Agent Security Assessment offer](ai-agent-security-assessment-offer.md) and the
[pilot success metrics](../architecture/pilot-success-metrics.md).
