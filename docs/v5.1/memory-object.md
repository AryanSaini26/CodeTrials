# Memory Object v1

A Memory Object is immutable, source-free security metadata about externally stored content. It is
not a content store, conversation record, embedding, or claim of truth. The object binds anonymous
scope, tenant, subject, origin, evidence and content hashes, authority, permitted influence,
sensitivity, purpose, bitemporal fields, lifecycle, derivations, corroboration, retention,
limitations, and an existing CodeTrials signing-provider signature.

`memory-object.v1` uses the controlled vocabularies in
`codetrials.memory_integrity.objects.types`. Unknown enum values fail validation. Scope, tenant, and
subject fields accept anonymous identifiers only; identity and source evidence are hash-bound.

Serialization uses the existing canonical JSON serializer. The object ID is deterministically
derived from stable identity fields. The signature covers every source-free field except signer
material and the signature itself. Fixture signatures support deterministic tests; Ed25519 objects
verify offline with embedded public material. Signatures establish recorded origin and integrity,
not truth.

Quarantined, disputed, superseded, stale, restricted, revoked, repair-pending, tombstoned, deleting,
deleted, or deletion-unverified objects must have `prohibited` influence. An untrusted observation
cannot become active. Purpose restrictions and limitations are mandatory, duplicate entries and
self-derivations are rejected, and recorded time cannot precede valid time.
