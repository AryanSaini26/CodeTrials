# Attested Execution Receipts

The native v1 receipt binds the subject, attested workload identity, Runtime Manifest, Attestation
Result, Passport, Action Permit, action/resource/input/output hashes, tool or model identity,
timings, result category, policy hashes, limitations, and signature.

Tool calls, model inference, and agent delegation use the same receipt with distinct execution
types. The existing replay ledger consumes the Action Permit once. Workflow receipts form a signed
hash chain, and offline verification checks exact expected bindings to prevent substitution.
Attested Inference Receipt and signed tool-call projections are experimental, work-in-progress
exports and never core dependencies.
