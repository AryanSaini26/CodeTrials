# Memory transactions

Memory Transaction v1 is a source-free projection over the existing v4.9 Transaction Journal. It
binds a snapshot and version vector, read and write sets, compare-and-set conditions, deterministic
preconditions, task/plan and journal references, backend guarantees, status, and reasons. The
projection appends precondition and finalization events to the durable v4.9 journal; it does not
create another coordinator.

Backends declare snapshot, compare-and-set, and atomic ledger/index capabilities. CodeTrials reports
`atomic`, `conditional`, or `best_effort` plus each missing guarantee. Unsupported atomicity is never
presented as success. Signed transaction receipts bind the transaction, sets, snapshot, journal
events, and the honest guarantee statement.
