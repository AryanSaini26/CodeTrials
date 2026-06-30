# AI Release Assurance — Demo Script

A reviewer-ready walkthrough: an AI agent opens a payment-logic PR, CodeTrials decides it is
safe to release with monitoring, then post-release telemetry shows a regression and CodeTrials
marks the outcome unsafe and generates a rollback plan. Generate a polished pack with
`codetrials release-assurance demo-pack --scenario ai-payment-regression --out release-assurance-demo/`.

## 3-minute version

1. **(0:00) Collect evidence.**
   `codetrials release-assurance collect --from-pr-fixture fixtures/releases/ai-pr-payment-change.json`
2. **(0:40) Risk + blast radius.** `codetrials release-assurance risk-profile latest` then
   `blast-radius latest` — high risk, payment domain.
3. **(1:20) Plan + monitors + gate.** `plan latest --strategy canary`, `monitor-pack latest`,
   `gate latest --mode enforce` → *release allowed with monitoring*.
4. **(2:00) Attest.** `attest latest --out a.json && attest-verify a.json`.
5. **(2:30) Post-release.** `telemetry replay --fixture fixtures/releases/telemetry/payment-regression.json`,
   `outcome latest` → *unsafe*, `rollback-plan latest`.

## 10-minute version

Walk the dashboard at `/app/release-assurance`: candidate, risk, blast radius, plan, gate,
monitor packs, outcome, rollback, attestation verification, compliance, and metrics. Show the
GitHub PR comment and check run, then build and verify the evidence bundle and the signed
attestation offline. Finish with `release-benchmark run all` and `v1.6 readiness`.

## What to emphasize

- CodeTrials **decides** whether an AI change is safe to release and **proves** the outcome.
- It never auto-deploys and never auto-rolls back production; rollback is a plan requiring
  confirmation.
- Every artifact is public-safe (categories, buckets, decisions, reason codes, hashes,
  signatures), and the attestation verifies fully offline.
- All telemetry is fixture/synthetic; no production figures are fabricated.
