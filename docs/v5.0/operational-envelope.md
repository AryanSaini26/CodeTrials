# Verified Operational Envelope

Verified Operational Envelope v1 binds a reviewed model and snapshot category, properties,
assumptions, explicit bounds, frozen Transaction Plan, participant contracts, authority, policy,
backend results, runtime guards, approvals, optional attested workload identity, expiry, and
limitations into one signed, source-free artifact. The binding hash and signature are independently
checked through the existing signing-provider interface.

The envelope is evidence for one exact operational configuration. Any plan, model, property,
participant-contract, authority, policy, configured runtime identity, signature, or expiry change
fails closed. The execution gate distinguishes verified execution, verified execution with active
runtime guards, required human approval, blocking evidence, inconclusive evidence, and staleness.
It does not execute the plan.

Action Permit v2 retains its existing type and now accepts an optional Operational Envelope hash.
Decision Receipt v2 similarly accepts an optional envelope reference. Both bindings remain
source-free and are verified by their existing permit and receipt mechanisms.
