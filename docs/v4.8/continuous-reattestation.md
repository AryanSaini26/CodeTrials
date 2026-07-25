# Continuous re-attestation

Schedules trigger provider collection only when due. Runtime snapshots compare measurements, TCB,
debug state, image, model, tools, configuration, policy, workload key, platform, and
reference/endorsement revocation. Drift is classified as expected rotation, approved update, review
required, blocking change, suspected compromise, or unavailable evidence.

Attestation events reuse the v4.4 Signals registry. Blocking, compromise, and unavailable-evidence
outcomes suspend identity, revoke active permits through local policy, and revoke future secret
release. Approved-update recovery requires an explicit approval hash and then fresh references,
attestation, identity rotation, and policy re-evaluation.
