# Participant state-machine modeling

Participant State Machine v1 imports a v4.9 Participant Capability Manifest by hash. It preserves
the manifest conformance status and limitations, creates bounded available/degraded/unavailable
states, and records operation, failure, and recovery transitions. Import does not upgrade trust:
`declared_untrusted` remains untrusted and observed/fixture conformance retains its exact label.

Every v4.9 Side-Effect Contract becomes a reviewed Transition Contract draft. The projection
records the source-state predicate, action and authority category, preconditions, resource reads
and writes, successful and failure outcomes, compensation relation, timing, observability,
limitations, and origin hash. Lost-response behavior remains visibly unmodeled when a participant
does not support reconciliation.
