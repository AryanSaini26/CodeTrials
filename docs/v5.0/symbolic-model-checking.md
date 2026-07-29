# Formal backend adapters

v5.0 defines one backend contract for availability detection, model validation, compilation,
isolated execution, time/memory limits, normalized results, counterexamples, assumptions,
completeness, and limitations. External backends are optional and unit tests use fixture outputs.

TLA+/PlusCal exports target transition-system review; TLC may establish an invariant only under its
exact reviewed model semantics. Apalache provides bounded checking. Alloy targets bounded
relationships, ownership, delegation, and configuration structure. Z3 handles satisfiability,
bounded paths, guard constraints, and later minimal-change queries. Maude export is experimental
and never a core requirement.

Timeout is inconclusive. Unavailable is unsupported. Malformed or failed output is backend failed.
Bounded success is only `no_counterexample_within_bound`. Backend disagreement always requires
review.
