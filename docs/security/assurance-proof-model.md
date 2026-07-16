# Assurance proof model

The assurance proof is an HMAC-signed attestation over a source-free evidence manifest. It is
verified generically (pop the signature, recompute over the canonical payload) like every other
CodeTrials proof, and independently offline by `codetrials-verify`.

## What the manifest covers

Contract-version hash, compiled-plan hash, result hash, per-objective result hashes, source-artifact
hashes, previous-run hash, exception-state hash, and remediation-state hash.

## What the proof means

The proof attests the **recorded assurance evidence over time** — not global runtime safety. It does
not change any customer system. Signing source-free artifact hashes only, it lets a reviewer confirm
exactly which source-free evidence produced a result.

## Verification and tampering

Verification requires no CodeTrials server, no repository checkout, no private source, no customer
account, and no network connection. Tampering with the contract, compiled plan, an objective result,
the manifest, the historical chain, an exception, remediation status, the signature, or any artifact
hash fails verification.
