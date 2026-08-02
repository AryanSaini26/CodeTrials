# Retrieval Guard and signed context assembly

Memory Retrieval Request v1 binds anonymous agent and sponsor identities, tenant, purpose, task and
action category, required authority/influence, allowed scopes, sensitivity allowance, time,
transaction/plan hash, policy hash, and a least-context limit.

Exact, vector, keyword, graph, temporal, and causal adapters may generate and relevance-rank
candidates. Candidate generation never determines authority. The guard independently applies
tenant/scope isolation, purpose limitation, authority and influence floors, current temporal state,
unresolved conflicts, and sensitivity flow. Similarity cannot override any denial.

Per-memory exclusion IDs and reasons stay in a private explanation. The public Context Pack includes
only admitted source-free hashes and categories plus aggregate exclusion counts. Minimization caps
the eligible set. The pack binds request, agent, task, purpose, validity, expiry, policy, and an
existing CodeTrials signature for offline verification.
