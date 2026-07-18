# Pilot deletion runbook

v4.4.1 deletion is conservative: never delete unrelated artifacts, source repository content, or
release artifacts by default.

## Backup before teardown

1. Stop pilot services.
2. Archive source-free artifacts.
3. Archive Decision Receipts and Signal Response Receipts.
4. Archive Trust Bundles.
5. Archive replay ledgers.
6. Record SHA-256 checksums.
7. Verify the archive before any restore.

## Restore test

1. Restore Trust Bundle.
2. Restore replay ledger.
3. Restore receipt archive.
4. Verify proofs offline.
5. Run the onboarding doctor.

## Deletion

1. Stop services.
2. Remove customer-specific artifacts.
3. Remove key references.
4. Remove vendor storage.
5. Remove enterprise storage.
6. Prune empty private directories.
7. Write a source-free deletion receipt.

Generate the source-free plan with:

```bash
uv run codetrials commercial production-pilot teardown-plan
```
