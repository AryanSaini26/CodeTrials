# CodeTrials Intelligence Network

The Intelligence Network is a privacy-safe, opt-in layer that makes every CodeTrials
deployment safer over time. It turns anonymized aggregate buckets — never source
code, diffs, prompts, paths, or identities — into failure fingerprints, signed
advisories, and updated policy/probe/attack packs.

## The loop

```
observe (aggregate buckets) -> fingerprint -> advise (signed) -> update (signed packs)
  -> simulate -> apply (dry-run + backup) -> prevent in customer repos
```

## Privacy invariants

A contribution carries **only** coarse buckets and category labels. It never
contains: source code, raw diffs, raw logs, prompts, Slack/issue/PR text, file
paths, repo names, company names, usernames, emails, secrets, or hidden test output.

Controls: dry-run preview, explicit consent, revocation, local-only mode, redaction
tests, k-anonymity / minimum-cohort thresholds for consortium aggregation, and a
signed contribution manifest. Two independent redaction guards plus a strict schema
validator run over every payload before anything leaves the machine.

## CLI quickstart

```bash
# Preview exactly what would be contributed, then consent.
codetrials intelligence preview latest
codetrials intelligence validate .codetrials/intelligence/preview.json
codetrials intelligence contribute latest --consent
codetrials intelligence status

# Fingerprints and signed advisories.
codetrials intelligence fingerprints build
codetrials intelligence advisories build
codetrials intelligence advisories verify CTA-2026-001

# Signed update feed and safe pack apply.
codetrials intelligence update --dry-run
codetrials intelligence packs verify
codetrials intelligence apply --pack agent-ci-weakening-2026-07 --dry-run
codetrials intelligence simulate --pack agent-ci-weakening-2026-07 --history 90d

# Mitigation, drift, releases.
codetrials mitigate advisory CTA-2026-001
codetrials intelligence drift report
codetrials agent releases detect

# Benchmark farm and certifications.
codetrials farm init && codetrials farm run
codetrials certify agent claude-code --scope repo --out cert.html
codetrials certify verify cert.json

# Policy optimizer and reviewer feedback.
codetrials policy optimize --history 90d
codetrials feedback label FINDING_ID --label false_positive

# Local-only tenant and opt-in consortium.
codetrials intelligence tenant build --local-only
codetrials consortium create fintech-agent-safety
codetrials consortium aggregate fintech-agent-safety --min-cohort 5

# Proof metrics and reports.
codetrials intelligence metrics
codetrials intelligence proof-report --out intelligence-proof.html
```

## Self-hosted ingestion service

```bash
codetrials intelligence serve --host 127.0.0.1 --port 8900
```

The ingestion API accepts only privacy-safe aggregate payloads, rejects forbidden
data, stores aggregates, and returns a signed receipt. It runs entirely offline.

## API and SDKs

- HTTP API: `POST /api/intelligence/v1/contributions`, `GET .../advisories`,
  `GET .../packs`, `GET .../drift`, `POST .../simulate`, plus `GET /openapi.json`.
- Python SDK: `sdk/python/codetrials_intelligence` (`IntelligenceClient`).
- TypeScript SDK: `sdk/typescript/src/intelligence.ts` (`IntelligenceClient`).
