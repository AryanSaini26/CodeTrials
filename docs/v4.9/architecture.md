# v4.9 Architecture

An authorized goal becomes a typed Intent, a deterministic Plan, and a signed frozen plan. The
coordinator checks participant contracts, preconditions, reservations, invariants, approvals, and
permits before prepare/commit. Every decision enters the append-only journal. Unknown effects enter
reconciliation; committed compensable effects enter the saga; irreversible residual state enters
manual recovery. Signed receipts bind the final state to the complete evidence set.

Durable backends own scheduling and recovery. CodeTrials owns transaction semantics and evidence.
Participants own their external effects. Guarantees are reported per effect, never as global ACID.
