# Verifiable Agent Memory and Causal Context Integrity Fabric

## Product decision

CodeTrials v5.1 is an integrity gateway for persistent agent state. It is not a memory database,
vector index, graph database, session service, RAG platform, agent framework, truth oracle, or
replacement for records management and DLP. Storage permission and influence authority are
separate decisions.

## Core records

- **Memory Object:** signed, source-free metadata describing a content hash, scope, subject, type,
  origin, authority, allowed influence, sensitivity, purpose, time, lifecycle, derivations,
  corroboration, retention, and limitations.
- **Origin:** an identified source actor/system/channel bound to existing identity evidence and an
  independence group. Authentic origin does not imply factual truth.
- **Source:** the channel through which an observation entered: human, system of record, tool,
  agent, web, repository, document, message, transaction, summary, import, or unknown.
- **Derivation:** a typed edge retaining every required source and authority floor through summary,
  copy, echo, consolidation, correction, or deletion.
- **Authority:** the maximum role a memory may play based on origin, review, and configured rules.
  Frequency, confidence, retrieval rank, repetition, and model/tool trust cannot raise it.
- **Influence:** a separate ceiling ranging from storage-only through planning, transaction
  precondition, approval/policy support, or prohibited.
- **Scope:** anonymous tenant/project/user/resource boundaries within which storage and influence
  are allowed.
- **Purpose:** a controlled reason for retrieval and influence, bound to agent, task, action, and
  time.
- **Validity:** bitemporal valid and recorded intervals plus supersession/staleness status.
- **Supersession:** a deterministic relationship in which a newer qualified object replaces an
  older object for current retrieval without erasing history.
- **Contradiction:** an explicit unresolved set of incompatible claims. Similarity and
  last-write-wins cannot choose an authoritative winner.
- **Context Pack:** a signed, minimal, expiring set of allowed memory hashes bound to retrieval
  request, purpose, agent, task, policy, authority, validity, and exclusion counts.
- **Influence Receipt:** signed evidence linking a Context Pack and its memory hashes to a plan,
  envelope, action, runtime, and result.
- **Repair Record:** signed evidence of impact scope, quarantine/correction/supersession actions,
  preserved unrelated memory, replay results, and backend verification limits.

## Invariants

1. A derivation receives no more authority or influence than its required dependencies unless an
   externally authorized elevation record permits it.
2. Summaries, trusted-tool echoes, cross-agent copies, consolidation, and repeated retrieval retain
   their original origin groups.
3. Unknown origin, stale state, unresolved authoritative conflict, scope mismatch, purpose
   mismatch, or adapter failure cannot satisfy a protected-action precondition.
4. Candidate generation may use similarity, keywords, graphs, or time, but candidate rank never
   determines authority.
5. Quarantine and repair operate over causal descendants and recorded influence while preserving
   unrelated objects.
6. Deletion claims are limited to configured backends that return verifiable evidence; unsupported
   external copies remain `deletion_unverified`.

## Workflow

```text
observation → origin binding → typed write request → deterministic Write Guard
  → quarantine or signed write receipt → append-only provenance/causal history
  → purpose/action-bound retrieval → deterministic Retrieval Guard
  → signed minimal Context Pack → frozen Transaction Plan / Operational Envelope
  → protected action → signed Memory Influence Receipt
  → monitoring → impact analysis → quarantine → selective repair/deletion records
```

LLMs may propose classifications, summaries, or explanations. They cannot approve authority,
change deterministic write/retrieval/repair/deletion decisions, resolve authoritative conflicts,
or weaken protected-action requirements.
