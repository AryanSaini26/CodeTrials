# Red-team evidence and proof (v2.4)

`redteam evidence` hashes the surface, catalog, suite, run, evaluation, score, remediation plan, and
policy pack into a public-safe evidence manifest, and can bundle/verify it. `redteam proof` binds
those hashes into one HMAC-SHA256 signature (the same key/helpers as the Gateway/Enterprise proofs).

Verification recomputes the signature; tampering with any bound artifact invalidates it. Missing
required artifacts are reported. Public-safe: hashes and a signature only.

```bash
codetrials redteam evidence latest --out redteam-evidence.json
codetrials redteam proof latest --out redteam-proof.json
codetrials redteam proof verify redteam-proof.json
```
