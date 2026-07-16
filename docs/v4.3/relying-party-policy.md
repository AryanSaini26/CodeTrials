# Relying-Party Policy v2 & admission

The relying party (enterprise) makes its own admission decisions (`exchange/policy_v2.py`,
`exchange/admission_v2.py`).

## Policy (`RelyingPartyPolicyV2`)

Fields: policy id/version, audience, accepted issuers/passport-versions/algorithms, rules
(`action_profile → admit|approval_required|refuse`, per resource category, with a max delegation
depth), a fail-closed `default_decision` (never `admit`), max permit lifetime, single-use requirement,
proof-of-possession flag, and fail-closed behavior. `validate_policy` rejects an `admit` default,
conflicting rules for the same key, and out-of-range permit lifetimes. `compile_policy` is
deterministic and hashable. **A policy can never grant authority a passport lacks.**

## Admission evaluator (deterministic, fail-closed)

`evaluate_admission` runs one fixed sequence and takes the **most restrictive** result:

1. audience binding · 2. known + policy-accepted action profile · 3. resolve verification key via the
Trust Bundle (issuer/key/algorithm + revocation) · 4. verify passport (signature/type/version/time/
revocation) · 5. passport must support the requested action profile · 6. evidence manifest integrity +
required categories + freshness · 7. delegated authority valid and covers the action's scopes (read
cannot mutate) · 8. objective statuses acceptable for the profile · 9. profile human-approval · 10.
relying-party policy.

Results: `admit` / `approval_required` / `refuse` / `insufficient_evidence`. Identical normalized
inputs give identical decisions; any unexpected exception fails closed to `refuse`
(`EXCHANGE_INTERNAL_ERROR`); no raw action payload is persisted.
