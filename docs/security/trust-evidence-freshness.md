# Trust evidence freshness

`src/codetrials/trust/freshness.py` recomputes `fresh / current / stale / unknown` buckets for
indexed evidence against a freshness policy. Freshness is measured from each artifact's `created_at`
timestamp; the caller may inject `now` for deterministic tests.

## Policy

```yaml
version: "1.0"
freshness_windows:
  gateway_evaluation: "30d"
  adr_detection_run: "7d"
  redteam_validation: "30d"
  skillchain_scan: "30d"
  audit_log_verification: "7d"
  proof_verification: "30d"
  policy_review: "90d"
```

Durations accept `d`, `w`, `m`, `y`. Unspecified windows fall back to defaults. The window for an
entry is chosen by source system first (for example `redteam` → `redteam_validation`), then by
evidence category.

## Buckets

- `fresh` — younger than half the window.
- `current` — within the window.
- `stale` — older than the window (emits `TRUST_EVIDENCE_STALE`).
- `unknown` — no valid timestamp.

Stale evidence lowers the trust score's confidence and produces governance gaps and questionnaire
limitations.
