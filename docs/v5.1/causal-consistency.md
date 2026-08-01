# Causal consistency and shared-memory ordering

Memory events may carry a Lamport counter and canonical version vector. Lamport clocks provide a
deterministic happens-before hint; version vectors distinguish before, after, equal, and concurrent
distributed writes. Causal Dependency records bind an event to its writer, memory, vector, clock,
and parent event IDs.

Concurrent non-authoritative metadata can merge only through deterministic set union. Content,
authority, influence, policy, authorization, and authoritative facts are outside that merge seam.
Concurrent authoritative writes create explicit conflict objects; last-write-wins is refused.
Policy revision and revocation state are monotonic.

Replication checkpoints bind a replica category to a version vector and ledger head. Signed Causal
Consistency Records package dependencies, conflicts, checkpoints, monotonic state, reasons, and the
decision for offline verification. Backend replication guarantees remain an explicit limitation.
