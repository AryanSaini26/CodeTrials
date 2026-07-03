# AgentOps Evidence Flow

Every AgentOps decision is backed by public-safe evidence that flows through the pipeline and is
bound into a signed proof.

## Flow

```
tasks.json ──► classified-tasks.json ──► benchmark-manifest.json ──► benchmark-results.json
     │                                                                       │
     ▼                                                                       ▼
routing-policy.yaml ◄── trust-model.json ◄──────────────────────────────────┘
     │
     ▼
routing-decision.json ──► shadow-decision.json
     │
     ▼
trace-session.json ──► prefix-features.json ──► monitor-result.json ──► intervention.json
     │                                                                       │
     └───────────────────────────► agentops-proof.json ◄────────────────────┘
```

## Proof binding

The proof binds hashes of the task, classified task, benchmark, trust model, routing policy,
routing decision, trace features, monitor result, and intervention into one HMAC-SHA256 signature
over canonical JSON. Tampering with any bound artifact invalidates the signature.

## Storage

Artifacts live under `.codetrials/agentops/latest/` (latest-pointer files) and keyed record
directories (`tasks/`, `benchmarks/`, `trust-models/`, `routing/`, `shadows/`, `traces/`,
`monitors/`, `interventions/`, `proofs/`, `demo-fixtures/`).

## Public-safe by construction

Only categories, buckets, decisions, reason codes, hashes, and signatures ever reach an artifact.
An opaque `raw_private_ref` hash may point to local-only detail that never leaves the machine.
