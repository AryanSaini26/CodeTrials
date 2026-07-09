# Sensor proof format

The sensor proof binds 15 artifacts — telemetry schema, privacy policy, per-source events, agent
traces, privacy check, event store, exports, replay result, Gateway/ADR/Trust feeds, and report —
into one HMAC-SHA256 signature over canonical JSON, using the same signing helpers/key as every
other CodeTrials proof.

Verification recomputes the signature over the proof dict minus its `signature`; tampering with any
bound artifact hash invalidates it. Public-safe: hashes and a signature only. `sensor proof verify`
and `sensor proof explain` inspect a proof; `sensor proof bundle latest` zips it.
