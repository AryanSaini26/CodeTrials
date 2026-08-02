# Memory Integrity API and SDKs

The local FastAPI contract is rooted at `/api/memory/v1`. Its eighteen neutral areas are objects,
origins, provenance, authority, temporal validity, causal state, writes, retrieval, Context Packs,
transactions, sharing, monitoring, repair, forgetting, influence, backends, benchmarks, and
readiness. `GET` returns a source-free projection; `POST` performs offline artifact verification.
Optional bearer authentication is available to embedded deployments.

Python users import `MemoryIntegrityClient` from `codetrials.memory_integrity` or
`codetrials_memory`. TypeScript users import it from `@codetrials/runtime`. Both expose areas,
readiness, verification, pilot-appliance, and commercial-offer semantics. The shared
`fixtures/memory/v5.1/golden/memory-integrity-vector.json` locks canonical cross-language hashing;
the Node verifier and Python standalone verifier check the same fixture offline.

The standalone `codetrials-verify` command supports Memory Object, Write Receipt, Provenance Bundle,
Authority Transition, Temporal Appraisal, Context Pack, Transaction Receipt, Sharing Receipt,
Influence Receipt, Repair Record, and Deletion Record. No verifier endpoint accepts private memory
content or performs external mutation.
