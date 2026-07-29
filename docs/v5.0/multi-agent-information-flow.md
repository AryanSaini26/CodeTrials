# Multi-agent and information-flow verification

Operational Twin composes immutable frozen Transaction Plans by reference, preserves each plan's
internal order, and explores bounded cross-plan interleavings deterministically. Shared-resource
effects are surfaced as conflicts requiring serialization. Delegated authority must remain a subset
of the parent authority, and circular delegation fails closed.

Information-flow analysis uses the explicit labels `public`, `internal`, `confidential`,
`restricted`, `secrets_adjacent`, `regulated`, and `unknown`. Labels propagate conservatively
across declared source-to-sink edges; unknown or unmodeled edges block. Bounded noninterference
compares low observations for enumerated executions that share a low input while high-input
categories vary.

These checks do not prove the absence of timing, storage, side-channel, covert, or otherwise
unmodeled flows. A passing result applies only to the declared finite graph, executions, labels,
observations, and bounds.
