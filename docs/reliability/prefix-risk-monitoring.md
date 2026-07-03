# Prefix-Risk Monitoring

Prefix-risk monitoring evaluates a **partial** agent trace to catch risky behavior before the final
result. It is the core of the early-warning system.

## Two layers

1. **Deterministic rules** (authoritative) — map prefix features to signals, reason codes, and the
   most-restrictive monitor decision. See the early-warning monitor architecture doc.
2. **Learned scaffold** (experimental) — a simple statistical scorer trained on fixture benchmark
   outcomes, scored on trace prefixes. Clearly labeled experimental; it augments, never replaces,
   the deterministic rules.

## Prefix features

All features are public-safe buckets, counts, or booleans derived from an ingested trace. Raw
paths, commands, prompts, and logs are dropped at ingestion. The feature vector is hashed
(`features_hash`) so the monitor result and proof can bind to exactly the inputs used.

## Determinism

Feature extraction and rule evaluation are deterministic: the same trace yields the same features
hash and the same decision, which makes results reproducible and proofs verifiable.

## Confidence

Monitor confidence is derived from the severity of the fired reason codes (critical → high,
high → medium, otherwise low). Low-confidence pauses are escalated to human ownership by the
intervention engine.
