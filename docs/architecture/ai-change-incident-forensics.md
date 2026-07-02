# AI Change Incident Forensics

CodeTrials incident forensics reconstructs a public-safe explanation of whether an AI-assisted
change plausibly contributed to an incident. It reuses local incident signals, release evidence,
timeline generation, causal graph construction, attribution, failure classification, impact
bucketing, recovery planning, postmortems, follow-ups, policy updates, and signed proofs.

The flow is:

1. ingest a sanitized incident signal;
2. link candidate release evidence;
3. build a timestamped public-safe timeline;
4. build a causal evidence graph;
5. classify AI-change attribution and failure mode;
6. generate recovery, verification, postmortem, follow-up, and policy artifacts;
7. bind public artifacts into a tamper-evident proof and evidence bundle.

This is not an incident-management system, observability backend, SIEM, or production rollback
engine. It stores categories, buckets, decisions, reason codes, hashes, and signatures. It does
not store private source, provider payloads, customer data, secrets, or operational logs.

