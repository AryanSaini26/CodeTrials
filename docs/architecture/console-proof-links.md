# Console proof links

The console verifies every area's stored proof **generically**. Every CodeTrials proof signs its
`to_dict(with_signature=False)` with the same HMAC helper, so verification simply loads the stored
proof JSON, pops `signature`, and recomputes the signature over the rest:

```python
data = dict(proof)
signature = data.pop("signature", None)
status = "valid" if verify_signature(data, signature) else "invalid"
```

`console.evidence.verify_linked_proofs(area_files)` reports per-area valid/invalid/missing/unknown
and an overall `CONSOLE_PROOFS_VALID` / `CONSOLE_PROOFS_INVALID`. There is no per-area coupling — a
tampered proof (any area) invalidates its own verification, which the console surfaces on the
Evidence page and as a `verify_proof` recommended action.
