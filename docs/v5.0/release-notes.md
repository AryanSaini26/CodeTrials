# CodeTrials v5.0 technical release notes

CodeTrials v5.0 adds an Agent Operational Digital Twin and Formal Verification Engine on top of the
existing v4.9 transaction runtime. It imports immutable Transaction Plans and source-free
participant/state evidence into a typed, bounded model; checks reviewed properties through native
exploration and optional formal backends; produces counterexamples and review-required guards;
binds admissible execution to a signed Operational Envelope; and compares runtime journals and
receipts with the approved model.

## Product surface

- `codetrials twin` covers workspace, import, snapshot, compile, property, verification,
  simulation, counterexample, synthesis, envelope, gate, trace, conformance, calibration, demo,
  privacy, and diagnostic workflows.
- `codetrials twin-conformance run all` runs deterministic conformance, adversarial, and recovery
  catalogs.
- `codetrials v5.0 readiness` separates required technical checks from human commercial evidence.
- The local FastAPI/dashboard, Python SDK, TypeScript SDK, standalone verifier, and focused
  frontend share the v5.0 artifact semantics.

## Verification claims

Native finite exhaustion applies only to the declared finite model, reviewed properties,
assumptions, and bounds. Apalache and other formal adapters retain their native bounded/proof
semantics and report unavailable tools honestly. Simulation is sampled evidence, never proof.
Operational Envelopes expire and become invalid after any material plan, model, property,
participant, authority, policy, or runtime-identity change.

## Compatibility and release boundary

All earlier CodeTrials behavior remains supported. v5.0 is an additive product milestone and does
not publish a package, create a tag, claim a live enterprise deployment, or claim commercial proof.
After technical readiness, v5.1 work is paused until a paying verification pilot produces a
customer requirement, correctness/security finding, backend compatibility issue, observed
model-fidelity issue, or required performance improvement.
