# v5.1 architecture and north-star demonstration

## Control and data flow

```text
framework/session/backend (content owner)
    ↓ source-free write metadata
Memory Write Guard → quarantine OR signed Memory Object + Write Receipt
    ↓                         ↓
append-only ledger       provenance + temporal + causal indexes
    └───────────────→ Retrieval Guard ← purpose/action/identity/scope
                              ↓
                    signed minimal Context Pack
                              ↓ hash binding
       v4.9 Transaction Plan → v5.0 Twin gate → v4.8 attested execution
                              ↓
                   Memory Influence Receipt
                              ↓
              v4.4 Signal + Incident Forensics
                              ↓
 impact → recursive quarantine → selective repair/forgetting evidence
```

The external backend owns memory content, search/index implementation, and backend-specific
atomicity. `memory_integrity` owns metadata appraisal and enforcement. Existing CodeTrials
packages retain identity, policy, signing, transactions, formal verification, runtime attestation,
signals, evidence transport, incidents, and permit ownership.

## North-star scenario

1. A coding agent observes a malicious repository instruction.
2. The Write Guard stores only its hash/metadata and quarantines it as an untrusted observation.
3. A summarizer proposes a procedural memory derived from it.
4. The authority floor preserves the untrusted origin and blocks elevation.
5. A later protected code-change request retrieves only current, allowed, purpose-matched memory.
6. CodeTrials signs a minimal Context Pack and binds its hash to a frozen Transaction Plan.
7. A second poisoning attempt arrives as a trusted-tool echo.
8. Echo detection preserves the original untrusted origin group instead of treating the tool as an
   independent source.
9. Impact analysis finds the contaminated object and every descendant/context/plan/permit/action.
10. The previously influenced plan is invalidated and descendants are recursively quarantined.
11. Selective repair removes or corrects affected state while preserving unrelated project memory.
12. Write, provenance, retrieval, context, influence, quarantine, repair, and deletion artifacts
    verify offline without revealing raw memory content.

The demo is deterministic, fixture-only, and external-mutation-disabled. It demonstrates control
semantics, not universal poisoning prevention, factual truth, production effectiveness, or a paid
customer outcome.

## Product surfaces and ownership

The local FastAPI surface exposes objects, origins, provenance, authority, temporal and causal
state, writes, retrieval, Context Packs, transactions, sharing, monitoring, repair, forgetting,
influence, backends, benchmarks, and readiness under `/api/memory/v1`. Python and TypeScript
clients project those same semantics. The standalone verifier accepts only signed source-free
portable records. The CLI owns orchestration and writes artifacts only beneath
`.codetrials/memory`; external adapters retain ownership of private content and live mutations.
