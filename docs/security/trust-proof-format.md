# Trust proof format

`src/codetrials/trust/proof.py` binds every Trust Center artifact into one HMAC-SHA256 signature over
canonical JSON, reusing the same signing key and helpers (`sign_canonical`, `verify_signature`) as
every other CodeTrials proof.

## Bound artifacts (by hash)

```text
evidence index, evidence freshness, governance inventory, control evaluation, framework map,
trust score, gap analysis, questionnaire answers, trust center export, audit package, OSCAL export
```

Plus `proof_version`, `proof_id`, `created_at`, `codetrials_version`, and `trust_state`.

## Verification

```bash
codetrials trust proof latest --out trust-proof.json
codetrials trust proof verify trust-proof.json
```

`verify_proof` recomputes the signature over the proof's dict-without-signature. Tampering with any
bound artifact hash (evidence index, framework map, questionnaire answers, …) invalidates the
signature. Missing required artifacts hash to the canonical empty value, so an incomplete run is
distinguishable from a complete one. The proof carries only hashes and a signature — no payloads.
