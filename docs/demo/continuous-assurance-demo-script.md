# Continuous Assurance demo script

A source-free, `local_demo` walkthrough. It makes no external calls and stores no private data.

## 3-minute demo

```
codetrials contract create --from-assessment latest --profile continuous-assurance
codetrials contract validate latest && codetrials contract compile latest
codetrials contract run latest
codetrials contract results latest
codetrials contract proof latest --out contract-proof.json
codetrials contract proof verify contract-proof.json
codetrials-verify contract-proof.json
```

## 10-minute demo

Convert a completed assessment into a versioned assurance contract, run a weekly evaluation over
existing evidence, detect a material degradation, track the remediation commitment, sign a proof,
and produce the weekly/executive/QBR reports plus a renewal package. Show the Continuous Assurance
surface at `/contracts`.

## Guarantees

- Source-free: objective categories, result statuses, buckets, and hashes only.
- `local_demo` labels are visible on every artifact and page.
- No external calls; deterministic and offline.
- No fabricated savings, ROI, incident-prevention, customer, or compliance claims.

The demo pack (`codetrials contract demo-pack`) writes every artifact plus 3-minute and 10-minute
scripts, a screenshot checklist, and a renewal package.
