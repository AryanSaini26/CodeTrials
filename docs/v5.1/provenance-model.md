# Memory provenance model

The append-only Memory Event Ledger covers proposals, admissions, quarantine, derivation,
consolidation, retrieval, context assembly, influence, status changes, repairs, tombstones, and
deletion. Sequence numbers, previous hashes, and canonical event hashes make truncation,
reordering, and modification detectable inside an artifact.

The source-free graph supports `observed_from`, `derived_from`, `summarized_from`, `copied_from`,
`echoed_from`, `contradicted_by`, `superseded_by`, `corroborated_by`, `influenced`, `repaired_by`,
and `deleted_by`. Missing referenced ancestors remain visible as completeness gaps. W3C PROV and
OpenLineage-shaped projections are interoperability views, not alternate sources of truth.

A Memory Provenance Bundle signs Memory Objects, Origin Records, ledger, graph, and completeness
appraisal together and verifies offline using existing fixture or Ed25519 provider material.
