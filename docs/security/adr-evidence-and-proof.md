# ADR evidence and proof

## Evidence bundle

`src/codetrials/adr/evidence.py` hashes every ADR artifact into a public-safe manifest and bundles
it into a zip. Slots include the telemetry manifest and sources, sessions, detection pack/results,
correlation graph, incidents, risk score, investigation timeline, response plan/result, SOC exports,
incident feedback, and **linked** Gateway/Enterprise/Red Team/Skillchain/WorkGraph proof hashes.

`verify_evidence_bundle` recomputes the manifest id from its slot hashes; a tampered or missing
bundle fails. Required slots are the telemetry manifest, agent sessions, and detection results.

## Proof

`src/codetrials/adr/proof.py` binds telemetry, sessions, detections, correlation, incidents, score,
timeline, response plan/result, and the evidence bundle into one HMAC-SHA256 signature over
canonical JSON. It reuses the same signing key and helpers as the Gateway/Enterprise/Red Team
proofs, so the signing boundary is defined once.

```bash
codetrials adr proof latest --out adr-proof.json
codetrials adr proof verify adr-proof.json
```

Verification recomputes the signature; tampering with any bound artifact (detections, incidents,
response result, evidence, …) invalidates it. Missing required artifacts fail.

## Privacy

Evidence and proof carry only hashes, counts, states, and a signature. They never contain payloads
or private data; both pass the forbidden-key check.
