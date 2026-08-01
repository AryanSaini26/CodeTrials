# Memory Write Guard

Memory Write Request v1 binds an anonymous writer and identity hash, signed origin, tenant/scope,
subject, content hash, controlled memory/source type, requested authority and influence,
sensitivity, purpose, evidence hashes, task/transaction hash, and time. It cannot contain raw
content. Deterministic channel classification is authoritative; an LLM-supplied classification is
advisory only.

The guard checks public-artifact privacy, exact and precomputed near duplicates, source/authority
compatibility, requested influence, quarantine, sensitivity, explicit review for policy,
authorization, and high-impact procedures, then contradiction and supersession before admission.
Low-trust repository, web, agent, summary, and unknown sources remain quarantined unless later
approved through the explicit authority workflow.

Every outcome gets a signed Memory Write Receipt. A receipt records hashes, categories, decisions,
review/quarantine state, and reason codes; it does not prove raw content was safe or true.
