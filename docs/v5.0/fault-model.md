# Scenario and fault simulation

Scenario v1 binds a source-free initial state, deterministic transition schedule, bounded steps,
faults, environment responses, seed, origin, review state, and limitations. Fault Model v1 covers
crash, timeout before/after possible effect, duplicate request, event reordering, lost response,
stale read, concurrent update, partition, lease expiry, participant recovery, delayed approval,
and incorrect participant declarations.

Deterministic simulation follows a reviewed schedule. Seeded Monte Carlo samples configured
transition weights and reports run counts, observed violation rate, completion, and coverage.
Coverage, ontology, and policy generators produce `review_required` drafts only.

Simulation outputs always set `proof_claim=false`. Comparison reports keep formal completeness and
sampled probability separate.
