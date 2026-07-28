# Durable Transaction Journal

The native journal is exclusive-writer, append-and-fsync JSONL with sequence numbers, event IDs,
transaction binding, and a hash chain. Snapshots bind to the journal head. Replay consumes recorded
decisions and never calls an LLM. Corruption is reported without destructive repair.
