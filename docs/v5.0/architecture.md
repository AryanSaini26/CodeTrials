# Operational Twin architecture and north-star scenario

## Control and data flow

```text
v4.9 frozen plan ─┐
participant contracts ─┤
source-free snapshot ───┼→ reviewed Operational Twin IR
authority + policy ─────┤          │
reviewed properties ────┘          ├→ native exhaustive exploration
                                   ├→ isolated formal backends
                                   └→ deterministic/stochastic simulation
                                              │
                              normalized honest verification result
                                  │ counterexample / suggestions
                                  └→ signed Operational Envelope
                                              │
                       existing gateway + Action Permit admission
                                              │
                                  v4.9 transaction execution
                                              │
                                  journal/receipt projection
                                              │
                              conformance, calibration, drift Signal
```

The Twin owns predictive model semantics. The transaction package owns execution and its journal.
Existing exchange/attestation packages own authorization, signing, replay protection, receipts,
and runtime identity. Existing Signals owns notifications. External backends own only their
checking semantics.

## North-star scenario

1. Two autonomous agents hold individually valid, frozen release Transaction Plans.
2. Both observe the same passed-CI release state.
3. Agent A changes the candidate version while Agent B relies on the stale CI observation.
4. A concurrent schedule lets B deploy a version whose current artifact has not passed CI.
5. Native breadth-first exploration reaches that schedule and reports
   `counterexample_found`, including the violated `deployment_requires_fresh_ci` property.
6. Minimization removes unrelated states, participants, and transitions.
7. The suggestion engine proposes a scoped deployment lease and a fresh-CI/version precondition.
8. A human reviews the model, property, assumptions, and plan-patch preview.
9. The revised finite model is fully exhausted with no violation; the result says
   `state_space_exhausted_no_violation`, not universal safety.
10. CodeTrials signs an Operational Envelope bound to the exact revised plan/model/properties.
11. The existing admission path verifies the envelope and allows the transaction.
12. The v4.9 coordinator executes it and records its durable journal and receipts.
13. The conformance engine projects those records, verifies the modeled transition sequence, and
    records a signed conformance result.

Any mutation, stale snapshot, unmodeled transition, missing runtime guard, expired approval, or
binding mismatch blocks or invalidates admission.
