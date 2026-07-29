# Abstraction and state-space management

v5.0 supports reviewed bounded-integer buckets, bounded collection cardinality, deterministic
identifier and participant symmetry canonicalization, conservative partial-order ample sets, and
property-directed state projection. Every reduction is deterministic.

Fidelity reports expose exact versus abstracted variables, enabled reductions, known precision
losses, soundness limitations, and the fixture/synthetic/calibration status. A counterexample
caused by an over-coarse abstraction may create a review-required refinement version while
preserving all prior model and result hashes.

Preflight estimation multiplies finite domain cardinalities, reports raw and symmetry-reduced upper
bounds, transition upper bounds, a state-count bucket, and whether native exhaustion is reasonable
under policy. Estimates are explicitly not verification or coverage claims.
