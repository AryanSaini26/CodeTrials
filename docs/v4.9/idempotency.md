# Idempotency

Fingerprints bind transaction, plan step, participant, operation, resource, arguments, and plan
version. Participant inbox and transactional outbox records prevent or identify duplicate delivery.
Only verified, unexpired results can be reused. A fingerprint reused with different arguments blocks.
