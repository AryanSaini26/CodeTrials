# v4.6 architecture

AuditOps sits above CodeTrials execution and TrustOps review evidence.

```text
engagement -> capability scope -> applicability -> plan -> approved execution
  -> provenance -> normalized results -> evidence sample -> reviewer judgment
  -> findings/remediation/retest -> signed record -> buyer/partner/underwriting exports
```

All public artifacts are source-free and contain only categories, hashes, statuses, reason codes,
record hashes, signatures, fixture/sample/observed labels, and aggregate metrics.

