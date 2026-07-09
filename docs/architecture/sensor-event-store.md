# Sensor event store

Canonical traces are stored as JSONL where each record is chained to the previous by a hash:

```text
entry_hash = sha256(prev_hash + "|" + canonical(event))
```

Tampering with any stored event breaks verification (`sensor store verify`). Summaries
(`store summarize`) are bucket-only. Compaction (`store compact`) dedupes by event id and rebuilds
the chain. No raw private data is ever stored.
