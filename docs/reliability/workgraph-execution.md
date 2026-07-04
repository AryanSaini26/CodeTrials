# WorkGraph execution

Execution reuses AgentOps and Runtime concepts and is **confirm-gated**.

## Modes

- **fixture** — fully offline; deterministic node outcomes from `output_contract["fixture_outcome"]`
  (`verified` | `fail` | `pause` | `human`). No external agents.
- **observe** — same as fixture but does not mutate without confirmation.
- **enforce** — requires an explicit `--confirm`; nodes run in isolated worktrees / Kernel where
  available.

## Scheduling

The execution plan computes topological levels (parallel where safe, sequential where dependencies
exist), blocks nodes whose upstream did not verify, and gates approval- and human-required nodes. A
max-concurrency limit and cost budget apply.

## Monitoring, verification, retry

- The node **monitor** aggregates per-node early-warning decisions, pauses risky nodes, and blocks
  downstream nodes when needed.
- **Verification** checks each node against its contract; failed/paused nodes become
  `node_retry_required`; human-required nodes are represented as a required state.
- The **retry engine** retries only failed nodes, preserves verified upstream, invalidates
  downstream only when inputs change, enforces a retry budget, switches to a fallback agent, and
  hands off to a human when the budget is exhausted.

Partial failures preserve evidence; pause/resume/cancel are confirm-gated.
