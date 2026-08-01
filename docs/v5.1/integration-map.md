# v5.1 memory-integrity integration map

## Audit result

CodeTrials already contains memory-adjacent systems, but none owns persistent-memory authority from
write through retrieval, action influence, quarantine, repair, and deletion verification. v5.1
therefore adds a narrow `memory_integrity` package. It does not own raw memory storage, embeddings,
generic retrieval, agent sessions, policy syntax, execution, signing, evidence storage, or incident
management.

| Proposed capability | Existing owner | Reuse path | Required extension | Duplicate risk | Compatibility concern | Privacy boundary | Test owner |
|---|---|---|---|---|---|---|---|
| Session/checkpoint inputs | Agent framework and backend adapters | Provider-neutral fixture adapters | Import source-free hashes and categories | Building another session store | Backend guarantees differ | No conversation history | adapter tests |
| Transient context/RAG | `context_firewall` | Context classification, graph, influence, gate | Persistent object and signed Context Pack bindings | Second RAG platform | Context-unit vocabulary mapping | No retrieved text or embeddings | retrieval tests |
| Evidence manifests | `evidence`, `exchange.evidence_manifest` | Existing content hashes and manifests | Memory provenance bundle projection | Parallel evidence store | Artifact-type versioning | Hashes and categories only | provenance tests |
| Provenance graphs | `evidence.provenance`, `context_firewall.graph` | Existing graph conventions | Memory derivation/repair/deletion relationships | Creating a generic graph database | W3C PROV identity mapping | Anonymous nodes only | provenance tests |
| Identity | `identity`, `attestation.identity` | Agent claims, scopes, workload identity | Origin and writer bindings | New IAM | Unknown identities fail closed | Identity hashes/categories only | origin tests |
| Delegated authority | `exchange.authority`, `identity.delegations` | Existing narrowing semantics | Memory authority/influence lattice | Second authorization engine | Lattice mapping must be monotonic | No principal identifiers | authority tests |
| Information flow | `twin.information_flow`, `context_firewall.data_flow` | Existing labels and sink analysis | Memory purpose/sensitivity enforcement | Divergent label framework | Unknown label stays restrictive | Labels, never payloads | flow tests |
| Signing | `exchange.signing` | Fixture/Ed25519 provider contract | Sign memory records and receipts | New cryptography | Existing algorithm/key material format | Public material only | verifier tests |
| Replay/event chains | `transactions.journal`, `exchange.replay` | Hash-chain and replay concepts | Memory event ledger with its own event vocabulary | Competing transaction journal | Ledger atomicity varies by backend | Source-free event metadata | ledger tests |
| Transaction Plans | `transactions.plans` | Frozen plan hashes and invalidation | Optional Context Pack binding | Replacing transaction execution | Additive schema compatibility | Hash reference only | integration tests |
| Transaction runtime | `transactions.coordinator` | Existing execution and journal | Memory transaction projection | Generic transaction runtime | Honest backend guarantees | No operation payloads | transaction tests |
| Operational Twin | `twin` | Assumptions, properties, envelopes, gates | Five memory-authority properties | Second formal verifier | Bounded/model-relative claims | Abstract state only | Twin integration tests |
| Action Permits/receipts | `exchange`, `attestation.receipts` | Existing optional bindings | Context/memory-policy/influence hashes | Competing permit format | Additive optional fields | Hash references only | receipt tests |
| Signals | `signals` | Event vocabulary and delivery | Memory-security event projection | Second signal bus | Subject taxonomy mapping | Source-free event fields | monitoring tests |
| Incident Forensics | `incident` | Causal timeline, impact, recovery | Memory compromise projection | Second incident system | Preserve evidence identifiers | No incident payloads | incident-link tests |
| Privacy enforcement | Package-specific guards plus existing scanners | Recursive forbidden-key/value checks | Memory-specific forbidden fields | Inconsistent privacy rules | Historical signed hashes may remain | Never publicize raw content | privacy tests |
| Standalone verifier | `external_verify`, `standard` | Existing artifact dispatch/result model | Eleven memory artifact families | Separate verifier binary | Recognition ordering | Offline, source-free inputs | verifier tests |
| APIs/dashboard | FastAPI dashboard registration | Existing local API patterns and auth | `/api/memory/v1` projections | New hosted service | Route collision/auth consistency | Local/source-free responses | API tests |
| SDKs | `sdk/python`, `sdk/typescript` | Existing client conventions/golden vectors | Memory Integrity clients | Agent framework SDK | Shared domain semantics | No raw payload methods | SDK tests |
| Commercial/readiness | Existing milestone readiness conventions | Private evidence and state machine | Memory-pilot offer/checks | Parallel CRM/billing | Human evidence never inferred | Commercial evidence remains private | readiness tests |

## Ownership rule

The memory-integrity package owns typed memory metadata, origin-bound authority, temporal and causal
appraisal, write/retrieval admission, Context Pack integrity, influence linkage, monitoring
projections, and selective repair/deletion evidence. Third-party systems continue to own content
and storage. Existing CodeTrials packages continue to own execution, authorization, signing,
formal verification, evidence transport, signals, incident response, and commercial operations.
