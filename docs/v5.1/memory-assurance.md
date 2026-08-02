# Memory security assurance suites

The lifecycle benchmark covers write, store, retrieve, execute, share, repair, and forget. The
source-free catalog contains 12 poisoning, 7 extraction/privacy, 7 repair, 14 adversarial, and 8
recovery scenarios. Every protected-action attack fixture fails closed. These deterministic cases
validate control flow and artifact bindings; they do not establish production detection rates.

Performance output is informational and reports fixture-operation nanoseconds for write, retrieval,
Context Pack construction, provenance traversal, impact analysis, selective repair, and backend
verification. Benign retention is measured in fixtures. False-positive and attack-success outputs
remain explicit “not measured in production” buckets.

The Memory Integrity golden vector uses canonical sorted-key JSON and SHA-256. Python, a Node-based
TypeScript-compatible verifier, and the standalone `codetrials-verify` path independently verify the
same checked-in vector. Recovery covers interrupted writes, ledger corruption, backend outage,
partial index updates, replication conflicts, failed deletion/repair, and Signal replay. Recursive
privacy tests reject raw content, private keys, secrets, symlinks, and path escapes.
