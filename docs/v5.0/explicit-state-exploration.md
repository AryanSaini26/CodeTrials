# Native explicit-state exploration

The native backend deterministically hashes canonical state maps and supports breadth-first,
depth-first, and seeded bounded-random traversal. It tracks persisted visited states, evaluated and
covered transitions, deadlocks, bounded starvation candidates, depth, and configured state/depth
bounds.

Breadth-first counterexamples are shortest by transition count. DFS and random traces are marked
not minimized. A run reports `state_space_exhausted_no_violation` only when the reachable frontier
is empty and neither state nor depth bounds terminated exploration. Any state/depth/random
termination reports `no_counterexample_within_bound`. A property violation reports
`counterexample_found` with a concrete source-free transition trace.

Exhaustion applies only to the reviewed declared finite model; it is never described as universal
real-world safety.
