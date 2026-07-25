# Composite runtime attestation

Composite evidence binds host/VM, TEE, container, workload, CPU/GPU, model, tools, configuration,
policy, and workload-key components through explicit parent relationships.

Completeness is contextual: GPU evidence can be absent for a CPU-only policy and mandatory for
confidential GPU inference. Every required component shares the composite nonce and freshness
limit. The weakest required component determines the result; invalid nesting, missing evidence,
stale evidence, debug mode, invalid signatures/chains, non-current TCB, or key mismatch fail closed.
Results are signed with the repository signing abstraction.
