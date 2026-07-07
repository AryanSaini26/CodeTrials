# Trust questionnaire engine

`src/codetrials/trust/questionnaire.py` builds security/vendor/governance/privacy questionnaire
profiles; `src/codetrials/trust/answer.py` generates **evidence-backed** answers.

## Profiles

`customer-security-review`, `vendor-risk`, `ai-governance`, `privacy-review`, `regulated-fintech`,
`internal-board-review`, `security-architecture-review`. Each question maps to the controls (and
evidence categories) that answer it.

## Answers

Every answer carries:

```text
answer · confidence · supporting controls · supporting evidence hashes
limitations · missing evidence · recommended remediation · reason codes
```

- **Fully supported** (all mapped controls satisfied with fresh evidence) → "Yes — supported by
  verifiable control evidence", high confidence.
- **Stale** supporting evidence → "Partially", medium confidence, `TRUST_EVIDENCE_STALE`.
- **Some controls unevidenced** → "Partially", medium confidence.
- **No supporting evidence** → "Insufficient evidence to answer affirmatively", low confidence,
  `TRUST_QUESTIONNAIRE_INSUFFICIENT_EVIDENCE`.

Answers are never overclaimed; unsupported items are flagged. Markdown and JSON renderings are
public-safe.
