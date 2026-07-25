# Attested gateway and protocol integration

CodeTrials v4.8 adds runtime attestation as an optional, additive gate to the
existing v4.3 admission evaluator. Identity, delegated authority, Assurance
Passport, runtime attestation, relying-party policy, and the action profile are
all evaluated; the most restrictive result wins.

Admitted actions receive an existing Action Permit with bindings to the Runtime
Manifest hash, Attestation Result hash, workload identity hash, attestation
expiry, and an execution-receipt obligation. The corresponding Decision Receipt
contains the same source-free evidence references.

One enforcement core is exposed through MCP tool, A2A delegated-task, GitHub/CI
runner, and generic HTTP sidecar adapters. A missing permit, a permit bound to a
different runtime, a stale attestation, or an unprotected route fails closed.
The adapters verify admission; they do not replace OAuth, GitHub webhook
authentication, enterprise identity, MCP authorization, or a service mesh.
