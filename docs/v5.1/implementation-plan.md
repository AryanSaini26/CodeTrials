# v5.1 implementation plan

CodeTrials v5.1 is delivered in sixteen phase-boundary commits:

0. repository audit, integration map, RFC, honesty boundary, and north-star architecture;
1. contained CLI, storage, profiles, reason codes, privacy, cleanup, and safety;
2. typed, scoped, signed Memory Objects;
3. origins, event ledger, provenance, W3C PROV/OpenLineage, and provenance bundles;
4. authority/influence lattice, non-malleable derivations, corroboration, and elevation records;
5. bitemporal validity, supersession, contradiction, freshness, and appraisal records;
6. causal clocks, dependency/conflict/merge semantics, replication, and consistency records;
7. deterministic Write Guard, quarantine/admission, and receipts;
8. deterministic Retrieval Guard, minimization, and signed Context Packs;
9. memory transactions and authority-narrowed multi-agent sharing;
10. poisoning/extraction/lifecycle monitoring projected through Signals;
11. impact, recursive quarantine, selective repair, forgetting, and deletion verification;
12. provider-neutral adapters and interoperability;
13. plan, Twin, attestation, permit, receipt, and action-influence integration;
14. lifecycle/security/adversarial/privacy/recovery/performance assurance suites; and
15. API, SDKs, verifier, frontend, pilot, readiness, documentation, and release verification.

Every phase preserves prior interfaces, uses source-free fixtures, runs focused tests plus Ruff,
Pyright, pytest, and the release check, updates `progress.md` and `CHANGELOG.md`, and is committed
with the existing repository identity. Live writes, repair, and deletion remain disabled unless a
configured adapter and explicit confirmation authorize them.
