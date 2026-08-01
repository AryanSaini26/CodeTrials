# Bitemporal validity and contradictions

Memory Objects record when a claim is valid in its source domain (`valid_from`, optional
`valid_to`) and when CodeTrials observed it (`recorded_at`, optional `superseded_at`). These clocks
are not interchangeable. Current and as-of retrieval require both visibility and validity;
historical retrieval can inspect prior state but retains its expired, stale, superseded, disputed,
or deleted labels.

Supersession requires the same anonymous tenant/scope/subject/type, a later recorded time, changed
content, and authority no weaker than the existing object. Last-write-wins alone is insufficient.
Freshness windows are deterministic per memory type.

Different content hashes for the same binding form an explicit contradiction set. Neither vector
similarity nor newest-record selection resolves it. A signed Temporal Appraisal Record captures the
mode, evaluation time, validity, freshness, lifecycle, contradictions, and reasons. It is an
appraisal of configured metadata, not a truth verdict.
