# Counterexamples

Counterexample Record v1 is a source-free, backend-neutral record of a concrete model violation.
It contains state hashes, transition and participant categories, resource-state categories, the
violated property, assumptions, bound, backend, minimality evidence, and limitations. It never
contains prompts, source code, raw payloads, credentials, or production data.

Breadth-first native traces retain their shortest-step claim. Additional minimization removes a
step or assumption only when a caller-supplied deterministic replay predicate confirms that the
same property remains violated. Without replay, the minimizer only canonicalizes metadata and does
not claim causal reduction. Causal explanations and comparisons are model-relative projections,
not claims about production root cause.
