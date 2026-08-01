# Memory-security honesty and privacy boundaries

## Distinct claims

| Concept | What CodeTrials can establish | What it cannot establish |
|---|---|---|
| Integrity | Recorded bytes/hashes and signed fields were not changed undetectably | That the content was correct |
| Authenticity | A configured signer or origin identity produced evidence | That the signer was honest |
| Provenance | Declared derivations and observed lifecycle events form a verifiable chain | Complete history outside integrated systems |
| Authority | A configured rule permits specified influence | Truth or correctness of the memory |
| Confidence | A source/model supplied an explicit confidence bucket | Permission to influence a protected action |
| Corroboration | Qualified independent origin groups support a claim | Truth, when all sources may be wrong |
| Truth | Not determined by CodeTrials | Universal factual correctness |
| Temporal validity | An object is within declared valid/recorded intervals and not superseded | That an upstream system is current |
| Retrieval relevance | A backend selected a candidate and deterministic policy allowed it | Semantic correctness of similarity/search |
| Action influence | A signed Context Pack was bound to a plan/action/result | That an LLM interpreted the memory correctly |

Signatures prove origin and integrity, not truth. Similarity is not authority. Repetition is not
independent corroboration. Summarization and consolidation cannot erase origins or elevate trust.
An agent or LLM cannot change a deterministic verdict; specifically, an LLM cannot change a deterministic verdict.

## Public-artifact boundary

Public artifacts may contain only anonymous IDs, categories, labels, buckets, lifecycle states,
decisions, reason codes, limitations, signatures, and hashes for content, evidence, derivations,
receipts, context packs, plans, actions, repairs, and deletion records.

They must never contain raw memory, conversations, prompts, completions, tool payloads, retrieved
context, embeddings, documents, images, source, repository/file identifiers, people/customer
identifiers, emails, URLs, hostnames, credentials, exact accounts, customer/health/financial data,
or invented customer, incident, production, revenue, compliance, or certification claims.

Private content deletion removes configured content and derived indexes. Historical signed hashes
may remain because they do not reproduce the deleted value. A rollback restores configured state;
it does not prove deletion of every external copy.

## Fail-closed boundary

Protected influence is denied on unknown authority, insufficient influence, stale or revoked
objects, unresolved authoritative conflict, tenant/scope/purpose/sensitivity mismatch, signature or
ledger failure, verification timeout, backend failure, or incomplete deletion when deletion is a
precondition. Detection is defense in depth; deterministic authority and policy checks remain the
enforcement boundary even when a poisoning detector misses an attack.
